import logging
import mimetypes
import smtplib
from PIL import Image, UnidentifiedImageError
from datetime import timedelta
from django.utils import timezone
from django.db import DatabaseError
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.models import Group
from django.contrib import messages
from django.core.mail import EmailMessage
from django.conf import settings
from django.db.models import Count, ProtectedError, F, Q
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.http import JsonResponse
from django.core.files.storage import default_storage
from django.http import FileResponse, Http404
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from prisonerManagementSystem.admission_forms import PunishmentForm, VisitationForm
from prisonerManagementSystem.user.forms import UserRegisterForm, UserLoginForm
from prisonerManagementSystem import admission_forms
from prisonerManagementSystem.decorators import permission_required, staff_required
from prisonerManagementSystem.models import (
    Convict, Remand, Ward, Offence, Contact, Release, PrisonerPhoto, BodyMarking, PrisonerEvent,
    RemandDischarge, About, AboutStatistics, Punishment, Visitation
)  # FingerprintRecord,

logger = logging.getLogger(__name__)

MAX_UPLOAD_SIZE = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
ALLOWED_PIL_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}


def _convicts(request):
    if request.prison is None:
        return Convict.objects.none()
    return Convict.objects.filter(prison=request.prison)


def _remands(request):
    if request.prison is None:
        return Remand.objects.none()
    return Remand.objects.filter(prison=request.prison)


@staff_required
@permission_required("prisonerManagementSystem.view_prisonerphoto")
def private_media_view(request, path):
    prisoner_media = (
            Q(prisoner_type="convict", prisoner_id__in=_convicts(request).values("prs_id"))
            | Q(prisoner_type="remand", prisoner_id__in=_remands(request).values("prs_id"))
    )
    allowed = (
            PrisonerPhoto.objects.filter(prisoner_media, image=path).exists()
            or BodyMarking.objects.filter(prisoner_media, photo=path).exists()
    )
    if not allowed:
        raise Http404
    try:
        file_handle = default_storage.open(path, "rb")
    except (OSError, ValueError):
        raise Http404
    response = FileResponse(
        file_handle,
        content_type=mimetypes.guess_type(path)[0] or "application/octet-stream",
    )
    response["Cache-Control"] = "private, no-store"
    return response


def register_view(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            viewer_group, _ = Group.objects.get_or_create(name="Viewer")
            user.groups.add(viewer_group)
            login(request, user)
            messages.success(
                request,
                'Account created successfully. You have been assigned the Viewer role.'
            )
            return redirect('login')
    else:
        form = UserRegisterForm()
    return render(request, 'user/accounts/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            next_url = request.GET.get('next', '')
            if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('home')
        messages.error(request, f'Invalid username or password.')
    else:
        form = UserLoginForm()
    return render(request, 'registration/login.html', {'form': form})


@staff_required
def about_view(request):
    about = About.objects.prefetch_related("statistics").first()
    if about is None:
        about = About(
            title="About Uganda Prisons Service",
            about_text="",
            challenges_title="Challenges and Reforms (1958–1988)",
            challenges_text="",
            modern_era_title="Modern Era and Transformation (1988–Present)",
            modern_era_text="",
        )

    stats = getattr(about, "statistics", None)
    if stats is None:
        stats = AboutStatistics()
    return render(request, "infor/about.html", {
        'about': about,
        'stats': stats,
    })

@staff_required
def contact_view(request):
    if request.method == 'POST':
        form = admission_forms.ContactForm(request.POST)
        if form.is_valid():
            contact_msg = form.save()

            if settings.CONTACT_RECIPIENTS:
                try:
                    email = EmailMessage(
                        subject=f"New Contact: {contact_msg.subject or 'No subject'}",
                        body=f"From: {contact_msg.name} <{contact_msg.email}>\n\n{contact_msg.message}",
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        to=settings.CONTACT_RECIPIENTS,
                        reply_to=[contact_msg.email],
                    )
                    email.send()
                    messages.success(request, 'Message Sent Successfully')
                except (OSError, smtplib.SMTPException):
                    logger.exception("Contact email delivery failed")
                    messages.warning(request, "Message saved, but email delivery failed.")
            else:
                messages.success(request, 'Message Sent Successfully')
            return redirect('home')
    else:
        form = admission_forms.ContactForm()
    return render(request, 'infor/contact.html', {'form': form})


@staff_required
def home_view(request):
    today = timezone.localdate()
    if request.prison:
        active_convicts = Convict.objects.filter(prison=request.prison, release_record__isnull=True)
        active_remands = Remand.objects.filter(prison=request.prison, discharge_record__isnull=True)
    else:
        active_convicts = Convict.objects.filter(release_record__isnull=True)
        active_remands = Remand.objects.filter(discharge_record__isnull=True)

    context = _home_dashboard_context(request)
    context.update({
        "station_setup_required": request.prison is None,
        "releasing_today": active_convicts.filter(epd=today).count(),
        "overdue_hearings": active_remands.filter(next_court_date__lt=today).count(),
    })
    return render(request, "management/dashboard.html", context)


def _home_dashboard_context(request):
    today = timezone.localdate()
    horizon_release = today + timedelta(days=30)
    horizon_hearing = today + timedelta(days=7)

    active_convicts = Convict.objects.filter(release_record__isnull=True)
    active_remands = Remand.objects.filter(discharge_record__isnull=True)

    discharge_count = PrisonerEvent.objects.filter(
        action="discharged", timestamp__date=today
    ).values("prisoner_number").distinct().count()

    release_count = PrisonerEvent.objects.filter(
        action="released", timestamp__date=today
    ).values("prisoner_number").distinct().count()

    transferred_count = PrisonerEvent.objects.filter(
        action="transferred", timestamp__date=today
    ).values("prisoner_number").distinct().count()

    releases_due = (
        active_convicts.filter(epd__gte=today, epd__lte=horizon_release)
        .select_related("ward_allocated")
        .order_by("epd")
    )

    hearings_due = (
        active_remands.filter(
            next_court_date__gte=today,
            next_court_date__lte=horizon_hearing,
        )
        .select_related("ward_allocated")
        .order_by("next_court_date")
    )

    releasing_today = active_convicts.filter(epd=today).count()
    overdue_hearings = active_remands.filter(next_court_date__lt=today).count()

    recent_convicts = active_convicts.select_related("offence").order_by("-date_of_admission")[:5]
    recent_remands = active_remands.select_related("offence").order_by("-date_of_admission")[:5]

    wards_qs = (
        Ward.objects.annotate(
            convict_count=Count(
                "convict_set",
                filter=Q(convict_set__release_record__isnull=True),
                distinct=True,
            ),
            remand_count=Count(
                "remand_set",
                filter=Q(remand_set__discharge_record__isnull=True),
                distinct=True,
            ),
        )
        .order_by("ward_name")
    )

    offences_qs = (
        Offence.objects.annotate(
            convict_count=Count(
                "convict_set",
                filter=Q(convict_set__release_record__isnull=True),
                distinct=True,
            ),
            remand_count=Count(
                "remand_set",
                filter=Q(remand_set__discharge_record__isnull=True),
                distinct=True,
            ),
        )
        .order_by("offence")
    )

    wards_page_obj = Paginator(wards_qs, 3).get_page(request.GET.get("wards_page"))
    offences_page_obj = Paginator(offences_qs, 3).get_page(request.GET.get("offences_page"))

    return {
        "today": today,
        "total_convicts": active_convicts.count(),
        "total_remands": active_remands.count(),
        "total_prisoners": active_convicts.count() + active_remands.count(),
        "discharge_count": discharge_count,
        "release_count": release_count,
        "transferred_count": transferred_count,
        "releases_due": releases_due,
        "hearings_due": hearings_due,
        "releasing_today": releasing_today,
        "overdue_hearings": overdue_hearings,
        "recent_convicts": recent_convicts,
        "recent_remands": recent_remands,
        "wards": wards_page_obj,
        "wards_page_obj": wards_page_obj,
        "offences": offences_page_obj,
        "offences_page_obj": offences_page_obj,
    }


# ___CONVICTS___


@staff_required
@permission_required("prisonerManagementSystem.add_convict")
def convict_create_view(request):
    if request.method == "POST":
        form = admission_forms.ConvictForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    convict = form.save(commit=False)
                    convict.prison = request.prison
                    convict.save()
                messages.success(request, "Convict admitted successfully.")
                return redirect("convicts_list")
            except (IntegrityError, ValidationError, DatabaseError) as exc:
                messages.error(request, f"Could not save convict: {exc}")
        else:
            messages.error(request, "Please correct the highlighted form errors.")
    else:
        form = admission_forms.ConvictForm()

    return render(request, "convicts/convicts_create.html", {"form": form})


@staff_required
@permission_required("prisonerManagementSystem.view_convict")
def convicts_list_view(request):
    query = request.GET.get('q', '').strip()
    convicts_list = _convicts(request).select_related('offence', 'ward_allocated').order_by('-date_of_admission')

    if query:
        convicts_list = convicts_list.filter(
            Q(prisoner_number__icontains=query) |
            Q(name__icontains=query) |
            Q(offence__offence__icontains=query) |
            Q(ward_allocated__ward_name__icontains=query)
        )

    sort_map = {
        'epd': F('epd').asc(nulls_last=True),
        'admission': '-date_of_admission',
        'name': 'name',
        'number': 'prisoner_number',
    }
    sort_param = request.GET.get('sort', '')
    sort_key = sort_map.get(sort_param, "-date_of_admission")
    convicts_list = convicts_list.order_by(sort_key)

    paginator = Paginator(convicts_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'convicts/convicts_list.html',
                  {
                      'convicts_list': page_obj,
                      'total_convicts': Paginator.count,
                      'query': query,
                      'sort': sort_param,
                  })


@staff_required
@permission_required("prisonerManagementSystem.view_convict")
def convict_detail_view(request, prs_id):
    convict_details = get_object_or_404(
        _convicts(request).select_related("offence", "ward_allocated", "release_record"),
        prs_id=prs_id,
    )
    form = admission_forms.ConvictViewForm(instance=convict_details)
    photos = PrisonerPhoto.objects.filter(
        prisoner_type="convict", prisoner_id=prs_id
    ).order_by("-is_primary", "-uploaded_at")
    markings = BodyMarking.objects.filter(
        prisoner_type="convict", prisoner_id=prs_id
    ).order_by("body_part", "marking_type")
    return render(request, "convicts/convict_details.html", {
        "form": form,
        "convict_details": convict_details,
        "photos": photos,
        "markings": markings,
    })


@staff_required
@permission_required("prisonerManagementSystem.change_convict")
def convict_update_view(request, prs_id):
    convict = get_object_or_404(_convicts(request), prs_id=prs_id)
    if request.method == "POST":
        form = admission_forms.ConvictForm(request.POST, instance=convict)
        if form.is_valid():
            try:
                with transaction.atomic():
                    updated_convict = form.save(commit=False)
                    updated_convict.prison = request.prison
                    updated_convict.save()
                messages.success(request, "Convict updated successfully.")
                return redirect("convict_details", prs_id=prs_id)
            except (IntegrityError, ValidationError, DatabaseError) as exc:
                messages.error(request, f"Could not update convict: {exc}")
        else:
            messages.error(request, "Please correct the highlighted form errors.")
    else:
        form = admission_forms.ConvictForm(instance=convict)

    return render(request, "convicts/convicts_create.html", {
        "form": form,
        "convict": convict,
    })


@staff_required
@permission_required("prisonerManagementSystem.delete_convict")
def convict_delete_view(request, prs_id):
    convict = get_object_or_404(_convicts(request), prs_id=prs_id)
    if request.method == 'POST':
        try:
            convict.delete()
        except ProtectedError:
            messages.error(
                request,
                "This convict can't be deleted - has a release record. "
                "Release records must be preserved for audit purposes.",
            )
            return redirect("convict_details", prs_id=prs_id)
        except Exception:
            messages.error(
                request,
                "Could not delete this convict due to a system constraint. "
                "Please try again or contact the administrator.",
            )
            return redirect("convict_details", prs_id=prs_id)

        messages.success(request, f'Convict num: {convict.prisoner_number} deleted successfully')
        return redirect('convicts_list')
    return render(request, 'convicts/convict_delete.html', {'convict': convict})


# ___REMAND___
@staff_required
@permission_required("prisonerManagementSystem.add_remand")
def remand_create_view(request):
    if request.method == "POST":
        form = admission_forms.RemandsForm(request.POST) if hasattr(admission_forms, "RemandsForm") else admission_forms.RemandForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    remand = form.save(commit=False)
                    remand.prison = request.prison
                    remand.save()
                messages.success(request, "Remand admitted successfully.")
                return redirect("remands_list")
            except IntegrityError as e:
                text = str(e).lower()
                if "offence_id" in text:
                    form.add_error("offence", "Please select an offence.")
                elif "prisoner_number" in text:
                    form.add_error("prisoner_number", "Prisoner number must be unique.")
                else:
                    form.add_error(None, "Could not save because a required field is missing or invalid.")
                messages.error(request, "Please correct the highlighted fields.")
            except (ValidationError, DatabaseError):
                form.add_error(None, "A database error occurred. Please check the highlighted fields.")
                messages.error(request, "Please correct the highlighted fields.")
        else:
            messages.error(request, "Please fill in all required fields highlighted below.")
    else:
        form = admission_forms.RemandsForm() if hasattr(admission_forms,
                                                        "RemandsForm") else admission_forms.RemandForm()

    return render(request, "remands/remand_create.html", {"form": form})


@staff_required
@permission_required("prisonerManagementSystem.view_remand")
def remands_list_view(request):
    query = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "").strip()
    today = timezone.localdate()

    remands_list = _remands(request).select_related(
        "offence", "ward_allocated", "discharge_record"
    ).all()

    if sort == "next_court_date":
        remands_list = remands_list.order_by(
            F("next_court_date").asc(nulls_last=True)
        )
    else:
        remands_list = remands_list.order_by("-date_of_admission")

    if query:
        remands_list = remands_list.filter(
            Q(prisoner_number__icontains=query)
            | Q(name__icontains=query)
            | Q(offence__offence__icontains=query)
            | Q(ward_allocated__ward_name__icontains=query)
        )

    total_count = remands_list.count()

    paginator = Paginator(remands_list, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "remands/remands_list.html",
        {
            "remands_list": page_obj,
            "total_remands": total_count,
            "query": query,
            "today": today,
            "sort": sort,
        },
    )


@staff_required
@permission_required("prisonerManagementSystem.view_remand")
def remand_detail_view(request, prs_id):
    remand_details = get_object_or_404(
        _remands(request).select_related("offence", "ward_allocated", "discharge_record"),
        prs_id=prs_id,
    )
    form = admission_forms.RemandViewForm(instance=remand_details)
    photos = PrisonerPhoto.objects.filter(
        prisoner_type="remand", prisoner_id=prs_id
    ).order_by("-is_primary", "-uploaded_at")
    markings = BodyMarking.objects.filter(
        prisoner_type="remand", prisoner_id=prs_id
    ).order_by("body_part", "marking_type")
    return render(request, "remands/remand_details.html", {
        "form": form,
        "remand_details": remand_details,
        "photos": photos,
        "markings": markings,
    })


@staff_required
@permission_required("prisonerManagementSystem.change_remand")
def remand_update_view(request, prs_id):
    remand = get_object_or_404(_remands(request), prs_id=prs_id)
    if request.method == "POST":
        form = admission_forms.RemandForm(request.POST, instance=remand)
        if form.is_valid():
            try:
                with transaction.atomic():
                    updated_remand = form.save(commit=False)
                    updated_remand.prison = request.prison
                    updated_remand.save()
                messages.success(request, "Remand updated successfully.")
                return redirect("remand_details", prs_id=prs_id)
            except (IntegrityError, ValidationError, DatabaseError) as exc:
                messages.error(request, f"Could not update remand: {exc}")
        else:
            messages.error(request, "Please correct the highlighted form errors.")
    else:
        form = admission_forms.RemandForm(instance=remand)

    return render(request, "remands/remand_create.html", {
        "form": form,
        "remand": remand,
    })


@staff_required
@permission_required("prisonerManagementSystem.delete_remand")
def remand_delete_view(request, prs_id):
    remand = get_object_or_404(_remands(request), prs_id=prs_id)
    if request.method == 'POST':
        try:
            remand.delete()
        except ProtectedError:
            messages.error(
                request,
                "This remand can't be deleted - has a discharge record. "
                "Discharge records must be preserved for audit purposes.",
            )
            return redirect("remand_details", prs_id=prs_id)
        except Exception:
            messages.error(
                request,
                "Could not delete this remand due to a system constraint. "
                "Please try again or contact the administrator.",
            )
            return redirect("remand_details", prs_id=prs_id)

        messages.success(request, f'Remand num: {remand.prisoner_number} deleted successfully')
        return redirect('remands_list')
    return render(request, 'remands/remand_delete.html', {'remand': remand})


# ___OFFENCE VIEWS___
@staff_required
@permission_required("prisonerManagementSystem.add_offence")
def offence_create_view(request):
    if request.method == 'POST':
        offence_form = admission_forms.OffenceForm(request.POST)
        if offence_form.is_valid():
            obj = offence_form.save()
            messages.success(request, f"{obj.offence} Added successfully")
            return redirect('offences_list')
        else:
            messages.error(request, "Could not save offence. Please fix the errors below.")
    else:
        offence_form = admission_forms.OffenceForm()

    return render(request, 'offences/offence_create.html', {
        'form': offence_form
    })


@staff_required
@permission_required("prisonerManagementSystem.view_offence")
def offences_list_view(request):
    query = request.GET.get('q', '').strip()
    offences_list = Offence.objects.all()

    if query:
        offences_list = offences_list.filter(
            Q(offence__icontains=query)
        )

    paginator = Paginator(offences_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'offences/offences_list.html',
                  {
                      'offences_list': page_obj,
                      'total_offences': Paginator.count,
                      'query': query,
                  })


@staff_required
@permission_required("prisonerManagementSystem.delete_offence")
def offence_delete_view(request, offence_id):
    offence = get_object_or_404(Offence, offence_id=offence_id)
    if request.method == 'POST':
        try:
            offence.delete()
            messages.success(request, f'{offence.offence} deleted Successfully')
            return redirect('offences_list')
        except ProtectedError:
            messages.error(request, f"Can't delete {offence.offence} - linked to a prisoner record")
        return redirect('offences_list')

    return render(request, 'offences/offence_delete.html', {'offence': offence})


# ___WARD VIEWS___
@staff_required
@permission_required("prisonerManagementSystem.add_ward")
def ward_create_view(request):
    if request.method == 'POST':
        ward_form = admission_forms.WardForm(request.POST)
        if ward_form.is_valid():
            obj = ward_form.save()
            messages.success(request, f"{obj.ward_name} Added successfully")
            return redirect('wards_list')
        else:
            messages.error(request, "Could not save ward. Please fix the errors below.")
    else:
        ward_form = admission_forms.WardForm()

    return render(request, 'wards/ward_create.html', {
        'form': ward_form
    })


@staff_required
@permission_required("prisonerManagementSystem.view_ward")
def wards_list_view(request):
    query = request.GET.get('q', '').strip()
    wards_list = Ward.objects.all()

    if query:
        wards_list = wards_list.filter(
            Q(ward_name__icontains=query)
        )

    paginator = Paginator(wards_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'wards/wards_list.html',
                  {
                      'wards_list': page_obj,
                      'total_wards': Paginator.count,
                      'query': query,
                  })


@staff_required
@permission_required("prisonerManagementSystem.delete_ward")
def ward_delete_view(request, ward_id):
    ward = get_object_or_404(Ward, ward_id=ward_id)
    if request.method == 'POST':
        try:
            ward.delete()
            messages.success(request, f"{ward.ward_name} deleted Successfully")
            return redirect('wards_list')
        except ProtectedError:
            messages.error(request, f"Can't delete {ward.ward_name} - linked a prisoner record")
            return redirect('wards_list')
    return render(request, 'wards/ward_delete.html', {'ward': ward})


@staff_required
@permission_required("prisonerManagementSystem.add_release")
def release_convict_view(request, prs_id):
    convict = get_object_or_404(_convicts(request), prs_id=prs_id)
    if hasattr(convict, "release_record"):
        messages.info(request, f"{convict.prisoner_number} is already released.")
        return redirect("convict_details", prs_id=prs_id)

    if request.method == "POST":
        form = admission_forms.ReleaseForm(
            request.POST, convict=convict, user=request.user
        )
        if form.is_valid():
            try:
                with transaction.atomic():
                    form.save()
                messages.success(
                    request,
                    f"{convict.prisoner_number} released successfully.",
                )
                return redirect("convict_details", prs_id=prs_id)
            except (IntegrityError, ValidationError, DatabaseError) as exc:
                messages.error(request, f"Could not release convict: {exc}")
        else:
            messages.error(
                request,
                "Release failed. Please correct the highlighted fields.",
            )
    else:
        form = admission_forms.ReleaseForm(convict=convict, user=request.user)

    return render(
        request,
        "convicts/release_form.html",
        {"form": form, "convict": convict},
    )


@staff_required
@permission_required("prisonerManagementSystem.view_release")
def release_certificate_view(request, prs_id):
    convict = get_object_or_404(_convicts(request), prs_id=prs_id)
    release = get_object_or_404(Release, convict=convict)
    html = render_to_string(
        "convicts/release_certificate.html",
        {"convict": convict, "release": release, "station_name": None},
        request=request,
    )
    return HttpResponse(html)


@staff_required
@permission_required("prisonerManagementSystem.add_remanddischarge")
def discharge_remand_view(request, prs_id):
    remand = get_object_or_404(_remands(request), prs_id=prs_id)
    if hasattr(remand, "discharge_record"):
        messages.info(request, f"{remand.prisoner_number} is already discharged.")
        return redirect("remand_details", prs_id=prs_id)

    if request.method == "POST":
        form = admission_forms.RemandDischargeForm(
            request.POST, remand=remand, user=request.user
        )
        if form.is_valid():
            try:
                with transaction.atomic():
                    form.save()
                messages.success(
                    request,
                    f"{remand.prisoner_number} discharged to court successfully.",
                )
                return redirect("remand_details", prs_id=prs_id)
            except (IntegrityError, ValidationError) as exc:
                messages.error(request, f"Discharge failed: {exc}")
        else:
            messages.error(
                request,
                "Discharge failed. Please correct the highlighted fields.",
            )
    else:
        form = admission_forms.RemandDischargeForm(
            remand=remand, user=request.user
        )

    return render(request, "remands/discharge_form.html", {
        "form": form,
        "remand": remand,
    })


@staff_required
@permission_required("prisonerManagementSystem.view_remanddischarge")
def discharge_certificate_view(request, prs_id):
    remand = get_object_or_404(_remands(request), prs_id=prs_id)
    discharge = get_object_or_404(RemandDischarge, remand=remand)
    html = render_to_string(
        "remands/discharge_certificate.html",
        {
            "remand": remand,
            "discharge": discharge,
            "station_name": None,
        },
        request=request,
    )
    return HttpResponse(html)


def _validate_image_upload(uploaded_file):
    if uploaded_file is None:
        return "Please select an image file."
    if uploaded_file.size > MAX_UPLOAD_SIZE:
        return "Image is too large. Maximum allowed size is 5 MB."

    filename = (getattr(uploaded_file, "name", "") or "").lower()
    ext = "." + filename.rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        return "Unsupported file extension. Allowed: JPG, JPEG, PNG, WEBP, GIF."

    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as img:
            fmt = (img.format or "").upper()
        uploaded_file.seek(0)
    except (UnidentifiedImageError, OSError, ValueError):
        return "The uploaded file is not a valid image."

    if fmt not in ALLOWED_PIL_FORMATS:
        return "Unsupported image format. Allowed: JPEG, PNG, WEBP, GIF."

    return None


@staff_required
@permission_required("prisonerManagementSystem.add_prisonerphoto")
def add_photo_view(request, prisoner_type, prs_id):
    prisoner_type = (prisoner_type or "").lower()
    if prisoner_type == "convict":
        prisoner = get_object_or_404(_convicts(request), prs_id=prs_id)
    elif prisoner_type == "remand":
        prisoner = get_object_or_404(_remands(request), prs_id=prs_id)
    else:
        messages.error(request, "Invalid prisoner type.")
        return redirect("search_prisoners")

    if request.method == "POST":
        form = admission_forms.PrisonerPhotoForm(request.POST, request.FILES)
        if form.is_valid():
            upload_error = _validate_image_upload(request.FILES.get("image"))
            if upload_error:
                messages.error(request, upload_error)
            else:
                try:
                    with transaction.atomic():
                        photo = form.save(commit=False)
                        photo.prisoner_type = prisoner_type
                        photo.prisoner_id = prisoner.prs_id
                        photo.prisoner_number = prisoner.prisoner_number
                        photo.convict = prisoner if prisoner_type == "convict" else None
                        photo.remand = prisoner if prisoner_type == "remand" else None
                        photo.uploaded_by = request.user
                        photo.save()
                    messages.success(request, "Photo uploaded successfully.")
                    return redirect(
                        "convict_details"
                        if prisoner_type == "convict"
                        else "remand_details",
                        prs_id=prs_id,
                    )
                except (IntegrityError, ValidationError, OSError) as exc:
                    logger.exception("Photo upload failed")
                    messages.error(request, f"Upload failed: {exc}")
        else:
            logger.warning("Photo form invalid: %s", form.errors.as_json())
            messages.error(
                request,
                "Upload failed. Please correct the highlighted fields.",
            )
    else:
        form = admission_forms.PrisonerPhotoForm()

    return render(
        request,
        "prisoners/add_photo.html",
        {
            "form": form,
            "prisoner": prisoner,
            "prisoner_type": prisoner_type,
        },
    )


@staff_required
@permission_required("prisonerManagementSystem.delete_prisonerphoto")
@require_POST
def delete_photo_view(request, photo_id):
    station_media = (
            Q(prisoner_type="convict", prisoner_id__in=_convicts(request).values("prs_id"))
            | Q(prisoner_type="remand", prisoner_id__in=_remands(request).values("prs_id"))
    )
    photo = get_object_or_404(
        PrisonerPhoto.objects.filter(station_media),
        photo_id=photo_id,
    )
    ptype, pid = photo.prisoner_type, photo.prisoner_id
    try:
        photo.delete()
        messages.success(request, "Photo deleted successfully.")
    except (IntegrityError, OSError) as exc:
        messages.error(request, f"Delete failed: {exc}")
    if ptype == "convict":
        return redirect("convict_details", prs_id=pid)
    return redirect("remand_details", prs_id=pid)


@staff_required
@permission_required("prisonerManagementSystem.add_bodymarking")
def add_marking_view(request, prisoner_type, prs_id):
    prisoner_type = (prisoner_type or "").lower()
    if prisoner_type == "convict":
        prisoner = get_object_or_404(_convicts(request), prs_id=prs_id)
    elif prisoner_type == "remand":
        prisoner = get_object_or_404(_remands(request), prs_id=prs_id)
    else:
        messages.error(request, "Invalid prisoner type.")
        return redirect("search_prisoners")

    if request.method == "POST":
        form = admission_forms.BodyMarkingForm(request.POST, request.FILES)
        if form.is_valid():
            photo_file = request.FILES.get("photo")
            upload_error = (
                _validate_image_upload(photo_file) if photo_file else None
            )
            if upload_error:
                messages.error(request, upload_error)
            else:
                try:
                    with transaction.atomic():
                        marking = form.save(commit=False)
                        marking.prisoner_type = prisoner_type
                        marking.prisoner_id = prisoner.prs_id
                        marking.prisoner_number = prisoner.prisoner_number
                        marking.convict = prisoner if prisoner_type == "convict" else None
                        marking.remand = prisoner if prisoner_type == "remand" else None
                        marking.recorded_by = request.user
                        marking.save()
                    messages.success(
                        request, "Body marking recorded successfully."
                    )
                    return redirect(
                        "convict_details"
                        if prisoner_type == "convict"
                        else "remand_details",
                        prs_id=prs_id,
                    )
                except (IntegrityError, ValidationError, OSError) as exc:
                    logger.exception("Body marking save failed")
                    messages.error(request, f"Recording failed: {exc}")
        else:
            logger.warning("Marking form invalid: %s", form.errors.as_json())
            messages.error(
                request,
                "Recording failed. Please correct the highlighted fields.",
            )
    else:
        form = admission_forms.BodyMarkingForm()

    return render(
        request,
        "prisoners/add_marking.html",
        {
            "form": form,
            "prisoner": prisoner,
            "prisoner_type": prisoner_type,
        },
    )


@staff_required
@permission_required("prisonerManagementSystem.view_prisonerevent")
def prisoner_audit_view(request, prisoner_type, prs_id):
    prisoner_type = (prisoner_type or "").lower()
    if prisoner_type == "convict":
        prisoner = get_object_or_404(
            Convict.all_objects.filter(prison=request.prison), prs_id=prs_id
        )
    elif prisoner_type == "remand":
        prisoner = get_object_or_404(
            Remand.all_objects.filter(prison=request.prison), prs_id=prs_id
        )
    else:
        messages.error(request, "Invalid prisoner type.")
        return redirect("search_prisoners")
    events = PrisonerEvent.objects.filter(
        prisoner_type=prisoner_type, prisoner_id=prs_id
    ).select_related("user")
    return render(
        request,
        "prisoners/audit_trail.html",
        {
            "events": events,
            "prisoner": prisoner,
            "prisoner_type": prisoner_type,
        },
    )


@staff_required
@permission_required("prisonerManagementSystem.view_convict")
def search_prisoners_view(request):
    q = request.GET.get("q", "").strip()
    results_convict = _convicts(request).none()
    results_remand = _remands(request).none()
    fp_matches = []

    errors = []
    searched = False
    has_results = False

    if q:
        searched = True
        try:
            results_convict = _convicts(request).filter(
                Q(nin__iexact=q)
                | Q(prisoner_number__icontains=q)
                | Q(name__icontains=q)
            ).select_related("ward_allocated", "offence")
            results_remand = _remands(request).filter(
                Q(nin__iexact=q)
                | Q(prisoner_number__icontains=q)
                | Q(name__icontains=q)
            ).select_related("ward_allocated", "offence")
            has_results = results_convict.exists() or results_remand.exists()

            if not has_results:
                logger.info("Search returned no results for q=%r (user=%s)", q, request.user)
        except Exception as exc:
            logger.exception("Search failed for q=%r", q)
            errors.append(
                "Search could not be completed. Please check your input and try again."
            )
            results_convict = _convicts(request).none()
            results_remand = _remands(request).none()
            has_results = False

    return render(
        request,
        "prisoners/search.html",
        {
            "q": q,
            "results_convict": results_convict,
            "results_remand": results_remand,
            "fp_matches": fp_matches,
            "errors": errors,
            "searched": searched,
            "has_results": has_results,
        },
    )


@staff_required
@permission_required("prisonerManagementSystem.view_reports")
def total_lockup_view(request):
    from django.utils import timezone
    from django.db.models import Count
    from datetime import date

    today = timezone.localdate()
    month_start = today.replace(day=1)
    if today.month == 12:
        month_end = date(today.year + 1, 1, 1)
    else:
        month_end = date(today.year, today.month + 1, 1)

    # --- Currently in lock-up: exclude released convicts & discharged remands ---
    convicts = _convicts(request).filter(release_record__isnull=True)
    remands = _remands(request).filter(discharge_record__isnull=True)

    # --- This month only ---
    convicts_this_month = _convicts(request).filter(
        date_of_admission__gte=month_start,
        date_of_admission__lt=month_end,
    )
    remands_this_month = _remands(request).filter(
        date_of_admission__gte=month_start,
        date_of_admission__lt=month_end,
    )

    released_this_month = _convicts(request).filter(
        release_record__isnull=False,
        release_record__release_date__gte=month_start,
        release_record__release_date__lt=month_end,
    )
    discharged_this_month = _remands(request).filter(
        discharge_record__isnull=False,
        discharge_record__discharge_date__gte=month_start,
        discharge_record__discharge_date__lt=month_end,
    )

    # --- Breakdown by type (uses the model choices — any option shows up) ---
    release_type_counts = (
        released_this_month
        .values("release_record__release_type")
        .annotate(total=Count("prs_id"))
        .order_by("-total")
    )
    discharge_type_counts = (
        discharged_this_month
        .values("discharge_record__discharge_type")
        .annotate(total=Count("prs_id"))
        .order_by("-total")
    )

    release_type_labels = dict(Release._meta.get_field("release_type").choices)
    discharge_type_labels = dict(RemandDischarge._meta.get_field("discharge_type").choices)

    release_breakdown = [
        {
            "label": release_type_labels.get(row["release_record__release_type"],
                                             row["release_record__release_type"] or "—"),
            "count": row["total"],
        }
        for row in release_type_counts
    ]
    discharge_breakdown = [
        {
            "label": discharge_type_labels.get(row["discharge_record__discharge_type"],
                                               row["discharge_record__discharge_type"] or "—"),
            "count": row["total"],
        }
        for row in discharge_type_counts
    ]

    context = {
        # --- Current lock-up ---
        "total_convicts": convicts.count(),
        "male_convicts": convicts.filter(gender__iexact="male").count(),
        "female_convicts": convicts.filter(gender__iexact="female").count(),

        "total_remands": remands.count(),
        "male_remands": remands.filter(gender__iexact="male").count(),
        "female_remands": remands.filter(gender__iexact="female").count(),

        # --- This month: admissions ---
        "convicts_admitted_this_month": convicts_this_month.count(),
        "male_convicts_admitted_this_month": convicts_this_month.filter(gender__iexact="male").count(),
        "female_convicts_admitted_this_month": convicts_this_month.filter(gender__iexact="female").count(),

        "remands_admitted_this_month": remands_this_month.count(),
        "male_remands_admitted_this_month": remands_this_month.filter(gender__iexact="male").count(),
        "female_remands_admitted_this_month": remands_this_month.filter(gender__iexact="female").count(),

        # --- This month: releases / discharges ---
        "released_this_month": released_this_month.count(),
        "discharged_this_month": discharged_this_month.count(),
        "release_breakdown": release_breakdown,
        "discharge_breakdown": discharge_breakdown,
        "month_label": today.strftime("%B %Y"),
    }

    context["total_lockup"] = context["total_convicts"] + context["total_remands"]
    context["total_male"] = context["male_convicts"] + context["male_remands"]
    context["total_female"] = context["female_convicts"] + context["female_remands"]

    context["total_admitted_this_month"] = (
            context["convicts_admitted_this_month"] + context["remands_admitted_this_month"]
    )
    context["total_male_admitted_this_month"] = (
            context["male_convicts_admitted_this_month"] + context["male_remands_admitted_this_month"]
    )
    context["total_female_admitted_this_month"] = (
            context["female_convicts_admitted_this_month"] + context["female_remands_admitted_this_month"]
    )

    context["total_left_this_month"] = context["released_this_month"] + context["discharged_this_month"]

    return render(request, "prisoners/total_lockup.html", context)


# ---------- Fingerprints ----------
# @login_required
# def add_fingerprint_view(request, prisoner_type, prs_id):
#     if prisoner_type == "convict":
#         prisoner = get_object_or_404(Convict, prs_id=prs_id)
#     else:
#         prisoner = get_object_or_404(Remand, prs_id=prs_id)
#
#     if request.method == "POST":
#         form = admission_forms.FingerprintRecordForm(request.POST)
#         if form.is_valid():
#             fp = form.save(commit=False)
#             fp.prisoner_type = prisoner_type
#             fp.prisoner_id = prisoner.prs_id
#             fp.prisoner_number = prisoner.prisoner_number
#             fp.captured_by = request.user
#             fp.save()
#             messages.success(request, "Fingerprint recorded.")
#             if prisoner_type == "convict":
#                 return redirect("convict_details", prs_id=prs_id)
#             return redirect("remand_details", prs_id=prs_id)
#     else:
#         form = admission_forms.FingerprintRecordForm()
#
#     return render(request, "prisoners/add_fingerprint.html", {
#         "form": form, "prisoner": prisoner, "prisoner_type": prisoner_type,
#     })


# ---------- FEATURE #48: Body Markings ----------


def _is_locked_out(prisoner):
    """Safely check if a convict has been released or remand discharged."""
    if isinstance(prisoner, Convict):
        return hasattr(prisoner, "release_record") and prisoner.release_record is not None
    return hasattr(prisoner, "discharge_record") and prisoner.discharge_record is not None


def _get_prisoner(request, prisoner_type, prs_id):
    if prisoner_type == "convict":
        prisoner = get_object_or_404(_convicts(request), prs_id=prs_id)
    elif prisoner_type == "remand":
        prisoner = get_object_or_404(_remands(request), prs_id=prs_id)
    else:
        return None, False
    return prisoner, _is_locked_out(prisoner)


def _date_range_from_period(period):
    today = timezone.localdate()
    if period == "today":
        return today, today
    if period == "week":
        return today - timedelta(days=7), today
    if period == "month":
        return today.replace(day=1), today
    return None, None  # all time


def _active_prisoner_choices(request):
    """Return grouped choices of active (not released/discharged) prisoners."""
    convicts = (
        _convicts(request)
        .filter(release_record__isnull=True)
        .order_by("name")
        .values_list("prs_id", "prisoner_number", "name")
    )
    remands = (
        _remands(request)
        .filter(discharge_record__isnull=True)
        .order_by("name")
        .values_list("prs_id", "prisoner_number", "name")
    )

    convict_choices = [
        (f"convict:{cid}", f"{pno} — {name}")
        for cid, pno, name in convicts
    ]
    remand_choices = [
        (f"remand:{rid}", f"{pno} — {name}")
        for rid, pno, name in remands
    ]
    return [
        ("Convicts", convict_choices),
        ("Remands", remand_choices),
    ]


# =========================
# PUNISHMENTS
# =========================

@staff_required
@permission_required("prisonerManagementSystem.view_punishment")
def punishment_list_view(request):
    # --- Record shortcut (dropdown at top of register) ---
    if request.method == "POST" and request.POST.get("action") == "record":
        selected = str(request.POST.get("prisoner", "")).strip()
        if ":" in selected:
            ptype, pid = selected.split(":", 1)
            if pid.isdigit() and ptype in ("convict", "remand"):
                return redirect("add_punishment", prisoner_type=ptype, prs_id=int(pid))
        messages.warning(request, "Please select a valid active prisoner first.")
        return redirect("punishments_list")

    q = str(request.GET.get("q", "")).strip()
    period = str(request.GET.get("period", "all")).strip() or "all"
    prisoner_filter = str(request.GET.get("prisoner", "")).strip()

    start_date, end_date = _date_range_from_period(period)

    station_records = Q(convict__prison=request.prison) | Q(remand__prison=request.prison)
    punishments = Punishment.objects.filter(station_records).select_related(
        "convict", "remand", "recorded_by"
    )

    if q:
        punishments = punishments.filter(
            Q(convict__name__icontains=q)
            | Q(convict__prisoner_number__icontains=q)
            | Q(remand__name__icontains=q)
            | Q(remand__prisoner_number__icontains=q)
            | Q(given_by__icontains=q)
            | Q(details__icontains=q)
        )

    if start_date and end_date:
        punishments = punishments.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date,
        )

    if prisoner_filter and ":" in prisoner_filter:
        parts = prisoner_filter.split(":", 1)
        if len(parts) == 2:
            ptype, pid = parts[0].strip(), parts[1].strip()
            if pid.isdigit():
                if ptype == "convict":
                    punishments = punishments.filter(convict_id=int(pid))
                elif ptype == "remand":
                    punishments = punishments.filter(remand_id=int(pid))

    today = timezone.localdate()
    station_punishments = Punishment.objects.filter(station_records)
    kpi_all = station_punishments.count()
    kpi_today = station_punishments.filter(created_at__date=today).count()
    kpi_month = station_punishments.filter(
        created_at__date__gte=today.replace(day=1)
    ).count()

    paginator = Paginator(punishments, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    period_choices = [
        ("all", "All Time"),
        ("today", "Today"),
        ("week", "Last 7 Days"),
        ("month", "This Month"),
    ]

    return render(request, "prisoners/punishment_list.html", {
        "page_obj": page_obj,
        "q": q,
        "period": period,
        "period_choices": period_choices,
        "prisoner_filter": prisoner_filter,
        "kpi_all": kpi_all,
        "kpi_today": kpi_today,
        "kpi_month": kpi_month,
        "active_prisoner_choices": _active_prisoner_choices(request),
    })


@staff_required
@permission_required("prisonerManagementSystem.add_punishment")
def add_punishment(request, prisoner_type, prs_id):
    prisoner, locked_out = _get_prisoner(request, prisoner_type, prs_id)
    if not prisoner:
        messages.error(request, "Prisoner record not found.")
        return redirect("punishments_list")

    if locked_out:
        messages.error(
            request,
            "Punishment cannot be recorded for a released or discharged prisoner.",
        )
        return redirect("punishments_list")

    if request.method == "POST":
        form = PunishmentForm(request.POST)
        if form.is_valid():
            p = form.save(commit=False)
            if prisoner_type == "convict":
                p.convict = prisoner
            else:
                p.remand = prisoner
            p.recorded_by = request.user
            p.save()
            messages.success(
                request,
                f"Punishment ({p.get_punishment_type_display()}) recorded for "
                f"{prisoner.prisoner_number} — {prisoner.name}.",
            )
            return redirect(
                "convict_details" if prisoner_type == "convict" else "remand_details",
                prs_id=prs_id,
            )
    else:
        form = PunishmentForm()

    # Show previous punishments for this prisoner on the form page
    prior = (
        prisoner.punishments.select_related("recorded_by").all()[:5]
    )

    return render(request, "prisoners/add_punishment.html", {
        "form": form,
        "prisoner": prisoner,
        "prisoner_type": prisoner_type,
        "prior_punishments": prior,
    })


@staff_required
@permission_required("prisonerManagementSystem.delete_punishment")
@require_POST
def delete_punishment(request, punishment_id):
    p = get_object_or_404(
        Punishment.objects.filter(
            Q(convict__prison=request.prison) | Q(remand__prison=request.prison)
        ),
        punishment_id=punishment_id,
    )
    target_type = "convict" if p.convict_id else "remand"
    target_id = p.convict.prs_id if p.convict_id else p.remand.prs_id
    p.delete()
    messages.success(request, "Punishment record removed.")
    return redirect(
        "convict_details" if target_type == "convict" else "remand_details",
        prs_id=target_id,
    )


# =========================
# VISITATIONS
# =========================

@staff_required
@permission_required("prisonerManagementSystem.view_visitation")
def visitation_list_view(request):
    # --- Record shortcut ---
    if request.method == "POST" and request.POST.get("action") == "record":
        selected = str(request.POST.get("prisoner", "")).strip()
        if ":" in selected:
            ptype, pid = selected.split(":", 1)
            if pid.isdigit() and ptype in ("convict", "remand"):
                return redirect("add_visitation", prisoner_type=ptype, prs_id=int(pid))
        messages.warning(request, "Please select a valid active prisoner first.")
        return redirect("visitations_list")

    q = str(request.GET.get("q", "")).strip()
    period = str(request.GET.get("period", "all")).strip() or "all"
    prisoner_filter = str(request.GET.get("prisoner", "")).strip()

    start_date, end_date = _date_range_from_period(period)

    station_records = Q(convict__prison=request.prison) | Q(remand__prison=request.prison)
    visitations = Visitation.objects.filter(station_records).select_related(
        "convict", "remand", "recorded_by"
    )

    if q:
        visitations = visitations.filter(
            Q(visitor_name__icontains=q)
            | Q(visitor_nin__icontains=q)
            | Q(visitor_phone__icontains=q)
            | Q(convict__name__icontains=q)
            | Q(convict__prisoner_number__icontains=q)
            | Q(remand__name__icontains=q)
            | Q(remand__prisoner_number__icontains=q)
        )

    if start_date and end_date:
        visitations = visitations.filter(
            visit_date__gte=start_date,
            visit_date__lte=end_date,
        )

    if prisoner_filter and ":" in prisoner_filter:
        parts = prisoner_filter.split(":", 1)
        if len(parts) == 2:
            ptype, pid = parts[0].strip(), parts[1].strip()
            if pid.isdigit():
                if ptype == "convict":
                    visitations = visitations.filter(convict_id=int(pid))
                elif ptype == "remand":
                    visitations = visitations.filter(remand_id=int(pid))

    today = timezone.localdate()
    station_visitations = Visitation.objects.filter(station_records)
    kpi_all = station_visitations.count()
    kpi_today = station_visitations.filter(visit_date=today).count()
    kpi_month = station_visitations.filter(
        visit_date__gte=today.replace(day=1)
    ).count()

    paginator = Paginator(visitations, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    period_choices = [
        ("all", "All Time"),
        ("today", "Today"),
        ("week", "Last 7 Days"),
        ("month", "This Month"),
    ]

    return render(request, "prisoners/visitation_list.html", {
        "page_obj": page_obj,
        "q": q,
        "period": period,
        "period_choices": period_choices,
        "prisoner_filter": prisoner_filter,
        "kpi_all": kpi_all,
        "kpi_today": kpi_today,
        "kpi_month": kpi_month,
        "active_prisoner_choices": _active_prisoner_choices(request),
    })


@staff_required
@permission_required("prisonerManagementSystem.view_convict")
def active_prisoners_json(request):
    q = str(request.GET.get("q", "")).strip()
    convicts = _convicts(request).filter(release_record__isnull=True)
    remands = _remands(request).filter(discharge_record__isnull=True)

    if q:
        convicts = convicts.filter(
            Q(name__icontains=q) | Q(prisoner_number__icontains=q) | Q(nin__icontains=q)
        )
        remands = remands.filter(
            Q(name__icontains=q) | Q(prisoner_number__icontains=q) | Q(nin__icontains=q)
        )

    results = []
    for c in convicts.order_by("name")[:25]:
        results.append({
            "value": f"convict:{c.prs_id}",
            "text": f"{c.prisoner_number} — {c.name} (Convict)",
            "type": "convict",
        })
    for r in remands.order_by("name")[:25]:
        results.append({
            "value": f"remand:{r.prs_id}",
            "text": f"{r.prisoner_number} — {r.name} (Remand)",
            "type": "remand",
        })
    return JsonResponse({"results": results})


@staff_required
@permission_required("prisonerManagementSystem.add_visitation")
def add_visitation(request, prisoner_type, prs_id):
    prisoner, locked_out = _get_prisoner(request, prisoner_type, prs_id)
    if not prisoner:
        messages.error(request, "Prisoner record not found.")
        return redirect("visitations_list")

    if locked_out:
        messages.error(
            request,
            "Visitation cannot be recorded for a released or discharged prisoner.",
        )
        return redirect("visitations_list")

    if request.method == "POST":
        form = VisitationForm(request.POST)
        if form.is_valid():
            v = form.save(commit=False)
            if prisoner_type == "convict":
                v.convict = prisoner
            else:
                v.remand = prisoner
            v.recorded_by = request.user
            v.save()
            messages.success(
                request,
                f"Visitation by {v.visitor_name} recorded for "
                f"{prisoner.prisoner_number} — {prisoner.name}.",
            )
            return redirect(
                "convict_details" if prisoner_type == "convict" else "remand_details",
                prs_id=prs_id,
            )
    else:
        form = VisitationForm()

    prior = prisoner.visitations.select_related("recorded_by").all()[:5]

    return render(request, "prisoners/add_visitation.html", {
        "form": form,
        "prisoner": prisoner,
        "prisoner_type": prisoner_type,
        "prior_visitations": prior,
    })


@staff_required
@permission_required("prisonerManagementSystem.delete_visitation")
@require_POST
def delete_visitation(request, visitation_id):
    v = get_object_or_404(
        Visitation.objects.filter(
            Q(convict__prison=request.prison) | Q(remand__prison=request.prison)
        ),
        visitation_id=visitation_id,
    )
    target_type = "convict" if v.convict_id else "remand"
    target_id = v.convict.prs_id if v.convict_id else v.remand.prs_id
    v.delete()
    messages.success(request, "Visitation record removed.")
    return redirect(
        "convict_details" if target_type == "convict" else "remand_details",
        prs_id=target_id,
    )


@staff_required
@permission_required("prisonerManagementSystem.view_punishment")
def prisoner_punishments_view(request, prisoner_type, prs_id):
    prisoner, locked_out = _get_prisoner(request, prisoner_type, prs_id)
    if not prisoner:
        messages.error(request, "Prisoner record not found.")
        return redirect("punishments_list")

    punishments = prisoner.punishments.select_related("recorded_by").all()
    paginator = Paginator(punishments, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "prisoners/prisoner_punishments.html", {
        "prisoner": prisoner,
        "prisoner_type": prisoner_type,
        "page_obj": page_obj,
        "locked_out": locked_out,
    })


@staff_required
@permission_required("prisonerManagementSystem.view_visitation")
def prisoner_visitations_view(request, prisoner_type, prs_id):
    prisoner, locked_out = _get_prisoner(request, prisoner_type, prs_id)
    if not prisoner:
        messages.error(request, "Prisoner record not found.")
        return redirect("visitations_list")

    visitations = prisoner.visitations.select_related("recorded_by").all()
    paginator = Paginator(visitations, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "prisoners/prisoner_visitations.html", {
        "prisoner": prisoner,
        "prisoner_type": prisoner_type,
        "page_obj": page_obj,
        "locked_out": locked_out,
    })
