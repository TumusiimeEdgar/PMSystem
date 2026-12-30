from datetime import date, timedelta
from django.db.models import Count, Q
from django.http import HttpResponse
from django.utils import timezone
import csv

from django.contrib import messages
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .views import _home_dashboard_context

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
    Release,
    RemandDischarge,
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
    if request.prison:
        active_convicts = Convict.objects.filter(
            prison=request.prison,
            release_record__isnull=True,
        )
        active_remands = Remand.objects.filter(
            prison=request.prison,
            discharge_record__isnull=True,
        )
    else:
        active_convicts = Convict.objects.none()
        active_remands = Remand.objects.none()

    total_convicts = active_convicts.count()
    total_remands = active_remands.count()

    context = {
        **_home_dashboard_context(request),
        "station_setup_required": request.prison is None,
        "active_staff": User.objects.filter(is_active=True, is_staff=True).count(),
        "recent_events": _station_events(request)[:8],
        "total_convicts": total_convicts,
        "total_remands": total_remands,
        "total_prisoners": total_convicts + total_remands,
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
    page_obj = Paginator(events, 5).get_page(request.GET.get("page"))
    return render(request, "management/activity.html", {
        "page_obj": page_obj,
        "query": query,
    })


def _report_period_bounds(request):
    period = str(request.GET.get("period", "month")).strip().lower()
    today = timezone.localdate()

    if period == "today":
        return period, today, today
    if period == "week":
        return period, today - timedelta(days=6), today
    if period == "year":
        return period, today.replace(month=1, day=1), today
    if period == "custom":
        def _d(v):
            try:
                y, m, d = (int(x) for x in str(v).split("-"))
                return date(y, m, d)
            except (ValueError, TypeError):
                return None
        f, t = _d(request.GET.get("from")), _d(request.GET.get("to"))
        if f and t and f <= t:
            return "custom", f, t
    return "month", today.replace(day=1), today


def _report_apply_period(qs, field, from_date, to_date):
    return qs.filter(**{f"{field}__gte": from_date, f"{field}__lte": to_date})


@permission_required("prisonerManagementSystem.view_reports")
def reports_view(request):
    station = request.prison
    convicts = Convict.objects.filter(prison=station) if station else Convict.objects.none()
    remands = Remand.objects.filter(prison=station) if station else Remand.objects.none()

    period, from_date, to_date = _report_period_bounds(request)
    selected_ward = (request.GET.get("ward") or "").strip()
    selected_user = (request.GET.get("user") or "").strip()

    if selected_ward.isdigit():
        convicts = convicts.filter(ward_allocated_id=int(selected_ward))
        remands = remands.filter(ward_allocated_id=int(selected_ward))

    conv_adm = _report_apply_period(convicts, "date_of_admission", from_date, to_date)
    rem_adm = _report_apply_period(remands, "date_of_admission", from_date, to_date)
    conv_rel = _report_apply_period(
        convicts.filter(release_record__isnull=False),
        "release_record__release_date",
        from_date,
        to_date,
    )
    rem_dis = _report_apply_period(
        remands.filter(discharge_record__isnull=False),
        "discharge_record__discharge_date",
        from_date,
        to_date,
    )

    release_labels = dict(Release._meta.get_field("release_type").choices)
    discharge_labels = dict(RemandDischarge._meta.get_field("discharge_type").choices)

    release_breakdown = [
        {
            "label": release_labels.get(
                r["release_record__release_type"],
                r["release_record__release_type"] or "—",
            ),
            "count": r["total"],
        }
        for r in conv_rel.values("release_record__release_type")
        .annotate(total=Count("prs_id"))
        .order_by("-total")
    ]
    discharge_breakdown = [
        {
            "label": discharge_labels.get(
                r["discharge_record__discharge_type"],
                r["discharge_record__discharge_type"] or "—",
            ),
            "count": r["total"],
        }
        for r in rem_dis.values("discharge_record__discharge_type")
        .annotate(total=Count("prs_id"))
        .order_by("-total")
    ]

    period_label_map = {
        "today": from_date.strftime("%d %b %Y"),
        "week": f"{from_date.strftime('%d %b')} – {to_date.strftime('%d %b %Y')}",
        "month": from_date.strftime("%B %Y"),
        "year": from_date.strftime("%Y"),
        "custom": f"{from_date.strftime('%d %b %Y')} – {to_date.strftime('%d %b %Y')}",
    }
    period_label = period_label_map.get(period, from_date.strftime("%B %Y"))

    # Ward occupancy (station-scoped)
    if station:
        wards_qs = (
            Ward.objects.annotate(
                convict_count=Count(
                    "convict_set",
                    filter=Q(convict_set__prison=station, convict_set__release_record__isnull=True),
                    distinct=True,
                ),
                remand_count=Count(
                    "remand_set",
                    filter=Q(remand_set__prison=station, remand_set__discharge_record__isnull=True),
                    distinct=True,
                ),
            )
            .order_by("ward_name")
        )
        offences_qs = (
            Offence.objects.annotate(
                convict_count=Count(
                    "convict_set",
                    filter=Q(convict_set__prison=station, convict_set__release_record__isnull=True),
                    distinct=True,
                ),
                remand_count=Count(
                    "remand_set",
                    filter=Q(remand_set__prison=station, remand_set__discharge_record__isnull=True),
                    distinct=True,
                ),
            )
            .order_by("offence")
        )
    else:
        wards_qs = Ward.objects.none()
        offences_qs = Offence.objects.none()

    if selected_ward.isdigit():
        wards_qs = wards_qs.filter(ward_id=int(selected_ward))

    events_qs = _station_events(request)
    if selected_user.isdigit():
        events_qs = events_qs.filter(user_id=int(selected_user))

    wards_page_obj = Paginator(wards_qs, 5).get_page(request.GET.get("wards_page"))
    offences_page_obj = Paginator(offences_qs, 5).get_page(request.GET.get("offences_page"))
    releases_page_obj = Paginator(release_breakdown, 5).get_page(request.GET.get("releases_page"))
    discharges_page_obj = Paginator(discharge_breakdown, 5).get_page(request.GET.get("discharges_page"))
    events_page_obj = Paginator(events_qs.select_related("user"), 5).get_page(request.GET.get("events_page"))

    return render(request, "management/reports.html", {
        "total_convicts": convicts.count(),
        "active_convicts": convicts.filter(release_record__isnull=True).count(),
        "total_remands": remands.count(),
        "active_remands": remands.filter(discharge_record__isnull=True).count(),
        "recent_events": events_page_obj,
        "events_page_obj": events_page_obj,
        "wards_page_obj": wards_page_obj,
        "offences_page_obj": offences_page_obj,
        "releases_page_obj": releases_page_obj,
        "discharges_page_obj": discharges_page_obj,
        "period": period,
        "period_label": period_label,
        "from_date": from_date,
        "to_date": to_date,
        "selected_ward": selected_ward,
        "selected_user": selected_user,
        "period_choices": [
            ("today", "Today"),
            ("week", "Last 7 Days"),
            ("month", "This Month"),
            ("year", "This Year"),
            ("custom", "Custom Range"),
        ],
        "ward_choices": Ward.objects.all().order_by("ward_name"),
        "admissions_period": {
            "total": conv_adm.count() + rem_adm.count(),
            "convicts": conv_adm.count(),
            "remands": rem_adm.count(),
            "male": conv_adm.filter(gender__iexact="male").count()
                    + rem_adm.filter(gender__iexact="male").count(),
            "female": conv_adm.filter(gender__iexact="female").count()
                      + rem_adm.filter(gender__iexact="female").count(),
        },
        "release_breakdown": release_breakdown,
        "discharge_breakdown": discharge_breakdown,
        "released_period": conv_rel.count(),
        "discharged_period": rem_dis.count(),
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


@permission_required("prisonerManagementSystem.view_reports")
def reports_export(request):
    report = (request.GET.get("report") or "").strip().lower()
    period, from_date, to_date = _report_period_bounds(request)

    if report == "punishments" and not request.user.has_perm(
        "prisonerManagementSystem.view_punishment"
    ):
        raise PermissionDenied
    if report == "visitations" and not request.user.has_perm(
        "prisonerManagementSystem.view_visitation"
    ):
        raise PermissionDenied

    if request.prison is None:
        raise PermissionDenied

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="report_{report}_{from_date}_{to_date}.csv"'
    )
    writer = csv.writer(response)

    convicts = Convict.objects.filter(prison=request.prison)
    remands = Remand.objects.filter(prison=request.prison)

    if report == "convicts":
        writer.writerow(["Prisoner No", "Name", "Gender", "Offence", "Ward",
                         "Admission", "EPD", "LPD", "Status"])
        qs = _report_apply_period(convicts, "date_of_admission", from_date, to_date)
        for c in qs.select_related("offence", "ward_allocated"):
            writer.writerow([c.prisoner_number, c.name, c.gender,
                             c.offence.offence if c.offence else "",
                             c.ward_allocated.ward_name if c.ward_allocated else "",
                             c.date_of_admission, c.epd or "", c.lpd or "",
                             c.prisoner_status])
    elif report == "remands":
        writer.writerow(["Prisoner No", "Name", "Gender", "Offence", "Ward",
                         "Admission", "Next Court Date", "Status"])
        qs = _report_apply_period(remands, "date_of_admission", from_date, to_date)
        for r in qs.select_related("offence", "ward_allocated"):
            writer.writerow([r.prisoner_number, r.name, r.gender,
                             r.offence.offence if r.offence else "",
                             r.ward_allocated.ward_name if r.ward_allocated else "",
                             r.date_of_admission, r.next_court_date or "",
                             r.remand_status])
    elif report == "releases":
        writer.writerow(["Release Date", "Prisoner No", "Name", "Type"])
        qs = _report_apply_period(
            convicts.filter(release_record__isnull=False),
            "release_record__release_date", from_date, to_date,
        )
        for c in qs.select_related("release_record"):
            writer.writerow([c.release_record.release_date, c.prisoner_number,
                             c.name, c.release_record.get_release_type_display()])
    elif report == "discharges":
        writer.writerow(["Discharge Date", "Prisoner No", "Name", "Type", "Court"])
        qs = _report_apply_period(
            remands.filter(discharge_record__isnull=False),
            "discharge_record__discharge_date", from_date, to_date,
        )
        for r in qs.select_related("discharge_record"):
            writer.writerow([r.discharge_record.discharge_date, r.prisoner_number,
                             r.name, r.discharge_record.get_discharge_type_display(),
                             r.discharge_record.court])
    elif report == "activity":
        writer.writerow(["Time", "Action", "Prisoner No", "Name", "User"])
        events = _station_events(request).filter(
            timestamp__date__gte=from_date, timestamp__date__lte=to_date
        )
        for e in events.select_related("user")[:5000]:
            writer.writerow([e.timestamp.isoformat(), e.get_action_display(),
                             e.prisoner_number, e.prisoner_name,
                             e.user.username if e.user else "System"])
    else:
        return HttpResponse("Unknown report type.", status=400)

    return response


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
