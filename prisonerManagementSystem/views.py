import logging
from datetime import date, timedelta

from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.db.models import F
from django.contrib import messages
from django.db.models import Count, ProtectedError, Q
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from prisonerManagementSystem.user.forms import UserRegisterForm, UserLoginForm
from django.contrib.auth.decorators import login_required
from prisonerManagementSystem import admission_forms
from prisonerManagementSystem.models import (Convict, Remand, Ward, Offence, Release, PrisonerPhoto,
                                             BodyMarking, PrisonerEvent) #  # FingerprintRecord,

logger = logging.getLogger(__name__)


def register_view(request):
    if request.method == 'POST':
        form= UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Account Created Successfully. You are now able to log in')
            return redirect('login')
    else:
        form = UserRegisterForm()
    return render(request, 'user/accounts/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            next_url = request.GET.get('next') or 'home'
            return redirect(next_url)
        messages.error(request, f'Invalid username or password.')
    else:
        form = UserLoginForm()
    return render(request, 'registration/login.html', {'form': form})


@require_POST
@login_required
def logout_view(request):
    if request.method == 'POST':
        logout(request)
        return redirect('login')


@login_required
def home_view(request):
    today = date.today()
    in_7_days = today + timedelta(days=7)
    in_30_days = today + timedelta(days=30)

    releases_due = list(
        Convict.objects
        .select_related("ward_allocated")
        .filter(epd__isnull=False, epd__lte=in_30_days)
        .order_by("epd")[:5]
    )

    hearings_due = list(
        Remand.objects
        .select_related("ward_allocated")
        .filter(next_court_date__isnull=False, next_court_date__lte=in_7_days)
        .order_by("next_court_date")[:5]
    )

    releasing_today = Convict.objects.filter(epd=today).count()

    overdue_hearings = Remand.objects.filter(
        next_court_date__isnull=False,
        next_court_date__lt=today,
    ).count()

    recent_convicts = (
        Convict.objects
        .select_related("ward_allocated")
        .order_by("-date_of_admission", "-prs_id")[:5]
    )
    recent_remands = (
        Remand.objects
        .select_related("ward_allocated")
        .order_by("-date_of_admission", "-prs_id")[:5]
    )

    wards = (
        Ward.objects
        .annotate(
            convict_count=Count("convict_set", distinct=True),
            remand_count=Count("remand_set", distinct=True),
        )
        .order_by("-convict_count", "-remand_count", "ward_name")
    )

    return render(request, 'home.html', {
        "today": today,
        "releases_due": releases_due,
        "hearings_due": hearings_due,
        "releasing_today": releasing_today,
        "overdue_hearings": overdue_hearings,
        "recent_convicts": recent_convicts,
        "recent_remands": recent_remands,
        "wards": wards,
    })

# ___CONVICTS___

# def _default_prison(request):
#     """Best-effort prison assignment for a new prisoner record."""
#     return (
#         getattr(getattr(request.user, "profile", None), "prison", None)
#         or Prison.objects.filter(is_default=True).first()
#         or Prison.objects.first()
#     )

@login_required
def convict_create_view(request):
    convict_form = admission_forms.ConvictForm()
    if request.method == 'POST':
        convict_form = admission_forms.ConvictForm(request.POST, request.FILES)
        if convict_form.is_valid():
            obj = convict_form.save()
            messages.success(request, f'Convict No. {obj.prisoner_number} - {obj.name} Admitted.')
            return redirect('convicts_list')
        else:
            for field, errors in convict_form.errors.items():
                for error in errors:
                    messages.error(request, f'{error}')

    return render(request, 'convicts/convicts_create.html', {
        'form': convict_form,
        'wards': Ward.objects.only('ward_id', 'ward_name'),
        'offences': Offence.objects.only('offence_id', 'offence'),
    })


@login_required
def convicts_list_view(request):
    query = request.GET.get('q', '').strip()
    convicts_list = Convict.objects.select_related('offence', 'ward_allocated').all().order_by('-date_of_admission')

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


@login_required()
def convict_detail_view(request, prs_id):
    convict_details = get_object_or_404(Convict.objects.select_related('offence', 'ward_allocated'), prs_id=prs_id)
    form = admission_forms.ConvictViewForm(instance=convict_details)

    photos = PrisonerPhoto.objects.filter(
        prisoner_type="convict", prisoner_id=prs_id
    )

    markings = BodyMarking.objects.filter(
        prisoner_type="convict", prisoner_id=prs_id
    )

    # fingerprints = FingerprintRecord.objects.filter(
    #     prisoner_type="convict", prisoner_id=prs_id
    # )

    return render(request, 'convicts/convict_details.html', {
        'form': form,
        'convict_details': convict_details,
        "photos": photos,
        "markings": markings,
        # "fingerprints": fingerprints,
    })


@login_required
def convict_update_view(request, prs_id):
    convict = get_object_or_404(Convict, prs_id=prs_id)
    if request.method == 'POST':
        form = admission_forms.ConvictForm(request.POST, request.FILES, instance=convict)
        if form.is_valid():
            form.save()
            messages.success(request, f"Convict number: {convict.prisoner_number}'s record Updated.")
            return redirect('convicts_list')
    else:
        form = admission_forms.ConvictForm(instance=convict)
    return render(request, 'convicts/convicts_update.html', {
        'form': form,
        'wards': Ward.objects.only('ward_id', 'ward_name'),
        'offences': Offence.objects.only('offence_id', 'offence'),
    })


@login_required
def convict_delete_view(request, prs_id):
    convict = get_object_or_404(Convict, prs_id=prs_id)
    if request.method == 'POST':
        convict.delete()
        messages.success(request, f'Convict num: {convict.prisoner_number} deleted successfully')
        return redirect('convicts_list')
    return render(request, 'convicts/convict_delete.html', {'convict': convict})


# ___REMAND___
@login_required
def remand_create_view(request):
    remand_form = admission_forms.RemandForm()
    if request.method == 'POST':
        remand_form = admission_forms.RemandForm(request.POST, request.FILES)
        if remand_form.is_valid():
            obj = remand_form.save()
            messages.success(request, f'Remand number: {obj.prisoner_number} admitted')
            return redirect('remands_list')
    else:
        for field, errors in remand_form.errors.items():
            for error in errors:
                messages.error(request, f'{error}')

    return render(request, 'remands/remand_create.html', {
        'form': remand_form,
        'wards': Ward.objects.only('ward_id', 'ward_name'),
        'offences': Offence.objects.only('offence_id', 'offence')
    })


@login_required()
def remands_list_view(request):
    query = request.GET.get('q', '').strip()
    remands_list = Remand.objects.select_related('offence', 'ward_allocated').all().order_by('-date_of_admission')

    if query:
        remands_list = remands_list.filter(
            Q(prisoner_number__icontains=query) |
            Q(name__icontains=query) |
            Q(offence__offence__icontains=query) |
            Q(ward_allocated__ward_name__icontains=query)
        )

    paginator = Paginator(remands_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'remands/remands_list.html',
                  {
                      'remands_list': page_obj,
                      'total_remands': Paginator.count,
                      'query': query,
                  })


@login_required()
def remand_detail_view(request, prs_id):
    remand_details = get_object_or_404(Remand.objects.select_related('offence', 'ward_allocated'), prs_id=prs_id)
    form = admission_forms.RemandViewForm(instance=remand_details)

    photos = PrisonerPhoto.objects.filter(
        prisoner_type="convict", prisoner_id=prs_id
    )

    markings = BodyMarking.objects.filter(
        prisoner_type="convict", prisoner_id=prs_id
    )

    # fingerprints = FingerprintRecord.objects.filter(
    #     prisoner_type="convict", prisoner_id=prs_id
    # )

    return render(request, 'remands/remand_details.html', {
        'form': form,
        'remand_details': remand_details,
        "photos": photos,
        "markings": markings,
        # "fingerprints": fingerprints,
    })


@login_required()
def remand_update_view(request, prs_id):
    remand = get_object_or_404(Remand, prs_id=prs_id)
    if request.method == 'POST':
        form = admission_forms.RemandForm(request.POST, request.FILES, instance=remand)
        if form.is_valid():
            form.save()
            messages.success(request, f"Remand number: {remand.prisoner_number}'s record Updated.")
            return redirect('remands_list')
    else:
        form = admission_forms.RemandForm(instance=remand)
    return render(request, 'remands/remand_update.html', {
        'form': form,
        'wards': Ward.objects.only('ward_id', 'ward_name'),
        'offences': Offence.objects.only('offence_id', 'offence'),
    })


@login_required
def remand_delete_view(request, prs_id):
    remand = get_object_or_404(Remand, prs_id=prs_id)
    if request.method == 'POST':
        remand.delete()
        messages.success(request, f'Remand num: {remand.prisoner_number} deleted successfully')
        return redirect('remands_list')
    return render(request, 'remands/remand_delete.html', {'remand': remand})


# ___OFFENCE VIEWS___
@login_required
def offence_create_view(request):
    offence_form = admission_forms.OffenceForm()
    if request.method == 'POST':
        offence_form = admission_forms.OffenceForm(request.POST)
        if offence_form.is_valid():
            obj = offence_form.save()
            messages.success(request, f"{obj.offence} Added successfully")
            return redirect('offences_list')
        else:
            offence_form = admission_forms.OffenceForm()
    return render(request, 'offences/offence_create.html', {
        'form': offence_form
    })

@login_required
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


@login_required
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
@login_required
def ward_create_view(request):
    ward_form = admission_forms.WardForm()
    if request.method == 'POST':
        ward_form = admission_forms.WardForm(request.POST)
        if ward_form.is_valid():
            obj = ward_form.save()
            messages.success(request, f"{obj.ward_name} Added successfully")
            return redirect('wards_list')
        else:
            ward_form = admission_forms.WardForm()
    return render(request, 'wards/ward_create.html', {
        'form': ward_form
    })

@login_required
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


@login_required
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


@login_required
def release_convict_view(request, prs_id):
    convict = get_object_or_404(Convict, prs_id=prs_id)
    if hasattr(convict, "release_record"):
        messages.info(request, f"{convict.prisoner_number} is already released.")
        return redirect("convict_details", prs_id=prs_id)

    if request.method == "POST":
        form = admission_forms.ReleaseForm(request.POST, convict=convict, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f"{convict.prisoner_number} released successfully.")
            return redirect("convict_details", prs_id=prs_id)
    else:
        form = admission_forms.ReleaseForm(convict=convict, user=request.user)

    return render(request, "convicts/release_form.html", {
        "form": form,
        "convict": convict,
    })


@login_required
def release_certificate_view(request, prs_id):
    convict = get_object_or_404(Convict, prs_id=prs_id)
    release = get_object_or_404(Release, convict=convict)
    html = render_to_string("convicts/release_certificate.html", {
        "convict": convict,
        "release": release,
        "station_name": None,
    }, request=request)
    return HttpResponse(html)


@login_required
@login_required
def add_photo_view(request, prisoner_type, prs_id):
    if prisoner_type == "convict":
        prisoner = get_object_or_404(Convict, prs_id=prs_id)
    else:
        prisoner = get_object_or_404(Remand, prs_id=prs_id)

    if request.method == "POST":
        print("POST keys:", list(request.POST.keys()))
        print("FILES keys:", list(request.FILES.keys()))
        form = admission_forms.PrisonerPhotoForm(request.POST, request.FILES)
        if form.is_valid():
            photo = form.save(commit=False)
            photo.prisoner_type = prisoner_type
            photo.prisoner_id = prisoner.prs_id
            photo.prisoner_number = prisoner.prisoner_number
            photo.uploaded_by = request.user
            photo.save()
            print("SAVED:", photo.photo_id, photo.image.path)
            messages.success(request, "Photo uploaded.")
            if prisoner_type == "convict":
                return redirect("convict_details", prs_id=prs_id)
            return redirect("remand_details", prs_id=prs_id)
        else:
            print("FORM INVALID:", form.errors)
            messages.error(request, f"Upload failed: {form.errors}")
    else:
        form = admission_forms.PrisonerPhotoForm()

    return render(request, "prisoners/add_photo.html", {
        "form": form,
        "prisoner": prisoner,
        "prisoner_type": prisoner_type,
    })


@login_required
@require_POST
def delete_photo_view(request, photo_id):
    photo = get_object_or_404(PrisonerPhoto, photo_id=photo_id)
    ptype, pid = photo.prisoner_type, photo.prisoner_id
    photo.delete()
    messages.success(request, "Photo deleted.")
    if ptype == "convict":
        return redirect("convict_details", prs_id=pid)
    return redirect("remand_details", prs_id=pid)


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

@login_required
def add_marking_view(request, prisoner_type, prs_id):
    if prisoner_type == "convict":
        prisoner = get_object_or_404(Convict, prs_id=prs_id)
    else:
        prisoner = get_object_or_404(Remand, prs_id=prs_id)

    if request.method == "POST":
        form = admission_forms.BodyMarkingForm(request.POST, request.FILES)
        if form.is_valid():
            marking = form.save(commit=False)
            marking.prisoner_type = prisoner_type
            marking.prisoner_id = prisoner.prs_id
            marking.prisoner_number = prisoner.prisoner_number
            marking.recorded_by = request.user
            marking.save()
            messages.success(request, "Body marking recorded.")
            if prisoner_type == "convict":
                return redirect("convict_details", prs_id=prs_id)
            return redirect("remand_details", prs_id=prs_id)
    else:
        form = admission_forms.BodyMarkingForm()

    return render(request, "prisoners/add_marking.html", {
        "form": form,
        "prisoner": prisoner,
        "prisoner_type": prisoner_type,
    })


@login_required
def prisoner_audit_view(request, prisoner_type, prs_id):
    events = PrisonerEvent.objects.filter(
        prisoner_type=prisoner_type, prisoner_id=prs_id
    ).select_related("user")
    if prisoner_type == "convict":
        prisoner = get_object_or_404(Convict, prs_id=prs_id)
    else:
        prisoner = get_object_or_404(Remand, prs_id=prs_id)
    return render(request, "prisoners/audit_trail.html", {
        "events": events, "prisoner": prisoner, "prisoner_type": prisoner_type,
    })


@login_required
def search_prisoners_view(request):
    q = request.GET.get("q", "").strip()
    fp_hash = request.GET.get("fp", "").strip()
    results_convict = Convict.objects.none()
    results_remand = Remand.objects.none()
    fp_matches = []

    if q:
        base_conv = Convict.objects.filter(
            Q(nin__iexact=q) | Q(prisoner_number__icontains=q) |
            Q(name__icontains=q)
        ).select_related("ward_allocated", "offence")
        base_rem = Remand.objects.filter(
            Q(nin__iexact=q) | Q(prisoner_number__icontains=q) |
            Q(name__icontains=q)
        ).select_related("ward_allocated", "offence")
        results_convict = base_conv
        results_remand = base_rem

    # FingerPrint Gadget needed
    # if fp_hash:
    #     fps = FingerprintRecord.objects.filter(template_hash__iexact=fp_hash)
    #     for fp in fps:
    #         if fp.prisoner_type == "convict":
    #             obj = Convict.objects.filter(prs_id=fp.prisoner_id).first()
    #         else:
    #             obj = Remand.objects.filter(prs_id=fp.prisoner_id).first()
    #         if obj:
    #             fp_matches.append({"fp": fp, "prisoner": obj})

    return render(request, "prisoners/search.html", {
        "q": q, # "fp": fp_hash,
        "results_convict": results_convict,
        "results_remand": results_remand,
        "fp_matches": fp_matches,
    })

