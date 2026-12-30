from django.contrib import admin
from django.db.models import Q

from prisonerManagementSystem.models import *


def _default_prison():
    return (
        Prison.objects.filter(is_default=True).first()
        or Prison.objects.first()
    )


class StationScopedAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        station = _default_prison()
        if hasattr(self.model, "all_objects"):
            queryset = self.model.all_objects.using(queryset.db)
        if station is None:
            return queryset.none()
        if self.model in (Convict, Remand):
            return queryset.filter(prison=station)
        if self.model is Release:
            return queryset.filter(convict__prison=station)
        if self.model is RemandDischarge:
            return queryset.filter(remand__prison=station)
        if self.model in (Punishment, Visitation):
            return queryset.filter(
                Q(convict__prison=station) | Q(remand__prison=station)
            )
        if self.model in (PrisonerEvent, PrisonerPhoto, BodyMarking):
            convict_ids = Convict.all_objects.filter(prison=station).values("prs_id")
            remand_ids = Remand.all_objects.filter(prison=station).values("prs_id")
            return queryset.filter(
                Q(prisoner_type="convict", prisoner_id__in=convict_ids)
                | Q(prisoner_type="remand", prisoner_id__in=remand_ids)
            )
        return queryset

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        station = _default_prison()
        related_model = db_field.remote_field.model
        if related_model is Convict and station:
            kwargs["queryset"] = Convict.objects.filter(prison=station)
        elif related_model is Remand and station:
            kwargs["queryset"] = Remand.objects.filter(prison=station)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_actions(self, request):
        actions = super().get_actions(request)
        if hasattr(self.model, "all_objects"):
            actions["restore_selected"] = (
                self.restore_selected,
                "restore_selected",
                "Restore selected soft-deleted records",
            )
        return actions

    def restore_selected(self, request, queryset):
        restored = 0
        for obj in queryset.filter(deleted_at__isnull=False):
            obj.restore()
            restored += 1
        self.message_user(request, f"Restored {restored} record(s).")


class WardAdmin(admin.ModelAdmin):
    list_display = ('ward_id', 'ward_name')


admin.site.register(Ward, WardAdmin)


class OffenceAdmin(admin.ModelAdmin):
    list_display = ('offence_id', 'offence')


admin.site.register(Offence, OffenceAdmin)


class ConvictAdmin(StationScopedAdmin):
    list_display = ('prisoner_number', 'name')
    exclude = ('prison',)
    readonly_fields = ('deleted_at',)

    def save_model(self, request, obj, form, change):
        obj.prison = _default_prison()
        super().save_model(request, obj, form, change)


admin.site.register(Convict, ConvictAdmin)


class RemandAdmin(StationScopedAdmin):
    list_display = ('prisoner_number', 'name')
    exclude = ('prison',)
    readonly_fields = ('deleted_at',)

    def save_model(self, request, obj, form, change):
        obj.prison = _default_prison()
        super().save_model(request, obj, form, change)


admin.site.register(Remand, RemandAdmin)


class PrisonAdmin(admin.ModelAdmin):
    list_display = ['prison_name']

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_default=True)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(Prison, PrisonAdmin)


class ContactAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'email', 'message', 'created_at']


admin.site.register(Contact, ContactAdmin)


class PrisonerEventAdmin(StationScopedAdmin):
    list_display = ['timestamp', 'action', 'prisoner_type', 'prisoner_number', 'prisoner_name', 'user']


admin.site.register(PrisonerEvent, PrisonerEventAdmin)


class ReleaseAdmin(StationScopedAdmin):
    list_display = [
        'created_at', 'convict', 'release_type',
        'witness_name', 'witness_contact', 'properties_returned',
        'release_date', 'remarks'
    ]


admin.site.register(Release, ReleaseAdmin)


class RemandDischargeAdmin(StationScopedAdmin):
    list_display = [
        'created_at', 'remand', 'court', 'discharge_type', 'discharged_by',
        'witness_name', 'witness_contact', 'properties_returned',
        'remarks'
    ]


admin.site.register(RemandDischarge, RemandDischargeAdmin)


class PrisonerPhotoAdmin(StationScopedAdmin):
    list_display = [
        'uploaded_at', 'prisoner_number', 'image', 'caption',
        'photo_type', 'uploaded_by',
    ]


admin.site.register(PrisonerPhoto, PrisonerPhotoAdmin)


class BodyMarkingAdmin(StationScopedAdmin):
    list_display = [
        'recorded_at', 'prisoner_number', 'body_part', 'marking_type', 'size_cm',
        'description', 'photo', 'recorded_by'
    ]


admin.site.register(BodyMarking, BodyMarkingAdmin)


@admin.register(Punishment)
class PunishmentAdmin(StationScopedAdmin):
    list_display = ("created_at", "convict", "remand", "punishment_type", "severity", "recorded_by")


@admin.register(Visitation)
class VisitationAdmin(StationScopedAdmin):
    list_display = ("visit_date", "visitor_name", "convict", "remand", "relationship", "recorded_by")


class AboutStatisticsInline(admin.StackedInline):
    model = AboutStatistics
    can_delete = False
    extra = 1
    max_num = 1
    fieldsets = (
        ("Current Structure & Statistics", {
            "fields": (
                "prison_units",
                "regional_administration",
                "academy_training_school",
                "district_administrative_units",
            )
        }),
        ("Staff Category", {
            "fields": ("uniformed_percent", "non_uniformed_percent")
        }),
        ("Staff Proportion by Gender", {
            "fields": ("male_percent", "female_percent")
        }),
    )


class AboutAdmin(admin.ModelAdmin):
    list_display = ("title", "updated_at")
    inlines = [AboutStatisticsInline]
    fieldsets = (
        ("Header", {"fields": ("title",)}),
        ("Main About Message", {"fields": ("about_text",)}),
        ("Challenges & Reforms", {
            "fields": ("challenges_title", "challenges_text")
        }),
        ("Modern Era & Transformation", {
            "fields": ("modern_era_title", "modern_era_text")
        }),
        ("Vision, Mission & Goal", {
            "fields": ("vision", "mission", "goal")
        }),
    )

    def has_add_permission(self, request):
        return not About.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(About, AboutAdmin)


@admin.register(AboutStatistics)
class AboutStatisticsAdmin(admin.ModelAdmin):
    list_display = ("about", "updated_at")


class SuperuserAdminSite(admin.AdminSite):
    def has_permission(self, request):
        return request.user.is_active and request.user.is_superuser


superuser_admin_site = SuperuserAdminSite(name="admin")
for registered_model, registered_admin in admin.site._registry.items():
    superuser_admin_site.register(registered_model, registered_admin.__class__)
