from django.contrib import admin

from prisonerManagementSystem.models import *

class WardAdmin(admin.ModelAdmin):
    list_display = ('ward_id','ward_name')

admin.site.register(Ward, WardAdmin)


class OffenceAdmin(admin.ModelAdmin):
    list_display = ('offence_id','offence')

admin.site.register(Offence, OffenceAdmin)

class ConvictAdmin(admin.ModelAdmin):
    list_display = ('prisoner_number','name')

admin.site.register(Convict, ConvictAdmin)

class RemandAdmin(admin.ModelAdmin):
    list_display = ('prisoner_number', 'name')

admin.site.register(Remand, RemandAdmin)

class PrisonAdmin(admin.ModelAdmin):
    list_display = ['prison_name']

admin.site.register(Prison, PrisonAdmin)

