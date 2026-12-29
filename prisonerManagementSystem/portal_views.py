from django.contrib import messages
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import permission_required, staff_required
from .models import (
    About,
    AboutStatistics,
    Convict,
    Offence,
    Prison,
    PrisonerEvent,
    Remand,
    Ward,
)
from .portal_forms import (
    AboutPortalForm,
    AboutStatisticsPortalForm,
    OffencePortalForm,
    PortalStaffForm,
    StationForm,
    WardPortalForm,
)


def _station_events(request):
    if request.prison is None:
        return PrisonerEvent.objects.none()
    convict_ids = Convict.all_objects.filter(prison=request.prison).values("prs_id")
    remand_ids = Remand.all_objects.filter(prison=request.prison).values("prs_id")
    return PrisonerEvent.objects.filter(
        Q(prisoner_type="convict", prisoner_id__in=convict_ids)
        | Q(prisoner_type="remand", prisoner_id__in=remand_ids)
    ).select_related("user")


@staff_required
def dashboard_view(request):
    convicts = Convict.objects.filter(prison=request.prison) if request.prison else Convict.objects.none()
    remands = Remand.objects.filter(prison=request.prison) if request.prison else Remand.objects.none()
    context = {
        "station_setup_required": request.prison is None,
        "total_convicts": convicts.count(),
        "total_remands": remands.count(),
        "total_prisoners": convicts.count() + remands.count(),
        "active_staff": User.objects.filter(is_active=True, is_staff=True).count(),
        "recent_events": _station_events(request)[:8],
    }
    return render(request, "management/dashboard.html", context)


@permission_required("prisonerManagementSystem.manage_station")
def station_manage_view(request):
    station = request.prison
    if request.method == "POST":
        form = StationForm(request.POST, instance=station)
        if form.is_valid():
            with transaction.atomic():
                station = form.save(commit=False)
                station.is_default = True
                station.save()
                Prison.objects.exclude(pk=station.pk).update(is_default=False)
            request.prison = station
            messages.success(request, "Operational station settings saved.")
            return redirect("management_station")
    else:
        form = StationForm(instance=station)
    return render(request, "management/station_form.html", {
        "form": form,
        "station": station,
    })


@permission_required("prisonerManagementSystem.manage_staff")
def staff_list_view(request):
    query = request.GET.get("q", "").strip()
    users = User.objects.filter(is_superuser=False).prefetch_related("groups").order_by("username")
    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
        )
    page_obj = Paginator(users, 20).get_page(request.GET.get("page"))
    return render(request, "management/staff_list.html", {
        "page_obj": page_obj,
        "query": query,
    })


@permission_required("prisonerManagementSystem.manage_staff")
def staff_edit_view(request, user_id=None):
    user = get_object_or_404(User, pk=user_id, is_superuser=False) if user_id else User()
    allow_admin_role = request.user.is_superuser
    if request.method == "POST":
        form = PortalStaffForm(
            request.POST,
            instance=user,
            allow_admin_role=allow_admin_role,
        )
        if form.is_valid():
            if user.pk == request.user.pk and not form.cleaned_data["is_active"]:
                form.add_error("is_active", "You cannot suspend your own account.")
            elif (
                form.cleaned_data["role"] == "Administrator"
                and not allow_admin_role
            ):
                raise PermissionDenied
            else:
                form.save()
                messages.success(request, "Staff account saved.")
                return redirect("management_staff")
    else:
        form = PortalStaffForm(instance=user, allow_admin_role=allow_admin_role)
    return render(request, "management/staff_form.html", {
        "form": form,
        "staff_user": user if user.pk else None,
    })


@permission_required("prisonerManagementSystem.view_reports")
def activity_view(request):
    query = request.GET.get("q", "").strip()
    events = _station_events(request)
    if query:
        events = events.filter(
            Q(prisoner_number__icontains=query)
            | Q(prisoner_name__icontains=query)
            | Q(action__icontains=query)
            | Q(description__icontains=query)
            | Q(user__username__icontains=query)
        )
    page_obj = Paginator(events, 30).get_page(request.GET.get("page"))
    return render(request, "management/activity.html", {
        "page_obj": page_obj,
        "query": query,
    })


@permission_required("prisonerManagementSystem.view_reports")
def reports_view(request):
    station = request.prison
    convicts = Convict.objects.filter(prison=station) if station else Convict.objects.none()
    remands = Remand.objects.filter(prison=station) if station else Remand.objects.none()
    return render(request, "management/reports.html", {
        "total_convicts": convicts.count(),
        "active_convicts": convicts.filter(release_record__isnull=True).count(),
        "total_remands": remands.count(),
        "active_remands": remands.filter(discharge_record__isnull=True).count(),
        "recent_events": _station_events(request)[:20],
    })


def _catalog_view(request, *, model, form_class, title, name_field, object_id=None):
    if object_id:
        instance = get_object_or_404(model, pk=object_id)
        required_permission = f"prisonerManagementSystem.change_{model._meta.model_name}"
    else:
        instance = None
        required_permission = f"prisonerManagementSystem.add_{model._meta.model_name}"
    if not request.user.has_perm(required_permission):
        raise PermissionDenied

    if request.method == "POST":
        form = form_class(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, f"{title} saved.")
            return redirect("management_catalog", catalog=model._meta.model_name)
    else:
        form = form_class(instance=instance)
    rows = model.objects.order_by(name_field)
    page_obj = Paginator(rows, 20).get_page(request.GET.get("page"))
    return render(request, "management/catalog.html", {
        "form": form,
        "page_obj": page_obj,
        "title": title,
        "model_name": model._meta.model_name,
        "object_id": object_id,
        "allow_add": request.user.has_perm(f"prisonerManagementSystem.add_{model._meta.model_name}"),
        "allow_change": request.user.has_perm(f"prisonerManagementSystem.change_{model._meta.model_name}"),
        "allow_delete": request.user.has_perm(f"prisonerManagementSystem.delete_{model._meta.model_name}"),
    })


@staff_required
def catalog_view(request, catalog):
    catalogs = {
        "offence": (Offence, OffencePortalForm, "Offences", "offence"),
        "ward": (Ward, WardPortalForm, "Wards", "ward_name"),
    }
    if catalog not in catalogs:
        raise PermissionDenied
    model, form_class, title, name_field = catalogs[catalog]
    if not request.user.has_perm(f"prisonerManagementSystem.view_{model._meta.model_name}"):
        raise PermissionDenied
    return _catalog_view(
        request,
        model=model,
        form_class=form_class,
        title=title,
        name_field=name_field,
    )


@staff_required
def catalog_edit_view(request, catalog, object_id=None):
    catalogs = {
        "offence": (Offence, OffencePortalForm, "Offences", "offence"),
        "ward": (Ward, WardPortalForm, "Wards", "ward_name"),
    }
    if catalog not in catalogs:
        raise PermissionDenied
    model, form_class, title, name_field = catalogs[catalog]
    if not request.user.has_perm(f"prisonerManagementSystem.view_{model._meta.model_name}"):
        raise PermissionDenied
    return _catalog_view(
        request,
        model=model,
        form_class=form_class,
        title=title,
        name_field=name_field,
        object_id=object_id,
    )


@permission_required("prisonerManagementSystem.change_about")
def about_manage_view(request):
    about = About.objects.first()
    statistics = AboutStatistics.objects.first()
    if request.method == "POST":
        form = AboutPortalForm(request.POST, instance=about)
        statistics_form = AboutStatisticsPortalForm(request.POST, instance=statistics)
        if form.is_valid() and statistics_form.is_valid():
            with transaction.atomic():
                about = form.save()
                stats = statistics_form.save(commit=False)
                stats.about = about
                stats.save()
            messages.success(request, "About page content saved.")
            return redirect("management_about")
    else:
        form = AboutPortalForm(instance=about)
        statistics_form = AboutStatisticsPortalForm(instance=statistics)
    return render(request, "management/about_form.html", {
        "form": form,
        "statistics_form": statistics_form,
    })


@require_POST
@permission_required("prisonerManagementSystem.manage_staff")
def staff_suspend_view(request, user_id):
    user = get_object_or_404(User, pk=user_id, is_superuser=False)
    if user.pk == request.user.pk:
        raise PermissionDenied("You cannot suspend your own account.")
    user.is_active = not user.is_active
    user.save(update_fields=("is_active",))
    messages.success(
        request,
        f"Account {'enabled' if user.is_active else 'suspended'}.",
    )
    return redirect("management_staff")


@staff_required
@require_POST
def catalog_delete_view(request, catalog, object_id):
    catalogs = {"offence": Offence, "ward": Ward}
    model = catalogs.get(catalog)
    if model is None:
        raise PermissionDenied
    if not request.user.has_perm(f"prisonerManagementSystem.delete_{model._meta.model_name}"):
        raise PermissionDenied
    item = get_object_or_404(model, pk=object_id)
    try:
        item.delete()
    except ProtectedError:
        messages.error(request, "This item is still used by prisoner records.")
    else:
        messages.success(request, f"{model._meta.verbose_name.title()} deleted.")
    return redirect("management_catalog", catalog=catalog)
