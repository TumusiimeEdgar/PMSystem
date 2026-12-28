from django.contrib import admin

from prisonerManagementSystem.models import *


class WardAdmin(admin.ModelAdmin):
    list_display = ('ward_id', 'ward_name')


admin.site.register(Ward, WardAdmin)


class OffenceAdmin(admin.ModelAdmin):
    list_display = ('offence_id', 'offence')


admin.site.register(Offence, OffenceAdmin)


class ConvictAdmin(admin.ModelAdmin):
    list_display = ('prisoner_number', 'name')


admin.site.register(Convict, ConvictAdmin)


class RemandAdmin(admin.ModelAdmin):
    list_display = ('prisoner_number', 'name')


admin.site.register(Remand, RemandAdmin)


class PrisonAdmin(admin.ModelAdmin):
    list_display = ['prison_name']


admin.site.register(Prison, PrisonAdmin)


class ContactAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'email', 'message', 'created_at']


admin.site.register(Contact, ContactAdmin)


class PrisonerEventAdmin(admin.ModelAdmin):
    list_display = ['timestamp', 'action', 'prisoner_type', 'prisoner_number', 'prisoner_name', 'user']


admin.site.register(PrisonerEvent, PrisonerEventAdmin)


class ReleaseAdmin(admin.ModelAdmin):
    list_display = [
        'created_at', 'convict', 'release_type',
        'witness_name', 'witness_contact', 'properties_returned',
        'release_date', 'remarks'
    ]


admin.site.register(Release, ReleaseAdmin)


class RemandDischargeAdmin(admin.ModelAdmin):
    list_display = [
        'created_at', 'remand', 'court', 'discharge_type', 'discharged_by',
        'witness_name', 'witness_contact', 'properties_returned',
        'remarks'
    ]


admin.site.register(RemandDischarge, RemandDischargeAdmin)


class PrisonerPhotoAdmin(admin.ModelAdmin):
    list_display = [
        'uploaded_at', 'prisoner_number', 'image', 'caption',
        'photo_type', 'uploaded_by',
    ]


admin.site.register(PrisonerPhoto, PrisonerPhotoAdmin)


class BodyMarkingAdmin(admin.ModelAdmin):
    list_display = [
        'recorded_at', 'prisoner_number', 'body_part', 'marking_type', 'size_cm',
        'description', 'photo', 'recorded_by'
    ]


admin.site.register(BodyMarking, BodyMarkingAdmin)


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
