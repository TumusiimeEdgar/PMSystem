from django.urls import path, include
from django.views.generic import RedirectView

from . import views
from . import portal_views

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='login', permanent=False)),
    # __USER__
    path('accounts/', include('django.contrib.auth.urls')),
    path('accounts/register/', views.register_view, name='register'),

    path('home/', portal_views.dashboard_view, name='home'),
    path('management/', portal_views.dashboard_view, name='management_dashboard'),
    path('management/station/', portal_views.station_manage_view, name='management_station'),
    path('management/staff/', portal_views.staff_list_view, name='management_staff'),
    path('management/staff/add/', portal_views.staff_edit_view, name='management_staff_add'),
    path('management/staff/<int:user_id>/edit/', portal_views.staff_edit_view, name='management_staff_edit'),
    path('management/staff/<int:user_id>/status/', portal_views.staff_suspend_view, name='management_staff_suspend'),
    path('management/activity/', portal_views.activity_view, name='management_activity'),
    path('management/reports/', portal_views.reports_view, name='management_reports'),
    path('management/reports/export/', portal_views.reports_export, name='management_reports_export'),
    path('management/content/', portal_views.about_manage_view, name='management_about'),
    path('management/catalog/<str:catalog>/', portal_views.catalog_view, name='management_catalog'),
    path('management/catalog/<str:catalog>/<int:object_id>/', portal_views.catalog_edit_view, name='management_catalog_edit'),
    path('management/catalog/<str:catalog>/<int:object_id>/delete/', portal_views.catalog_delete_view, name='management_catalog_delete'),

    # ___CONVICT URLS___
    path('convict/add/', views.convict_create_view, name='add_convict'),
    path('convicts/', views.convicts_list_view, name='convicts_list'),
    path('convict/update/<int:prs_id>/', views.convict_update_view, name='update_convict'),
    path('convict/delete/<int:prs_id>/', views.convict_delete_view, name='delete_convict'),
    path('convict/<int:prs_id>/view/', views.convict_detail_view, name='convict_details'),

    # ___REMAND URLS___
    path('remand/add/', views.remand_create_view, name='add_remand'),
    path('remand/', views.remands_list_view, name='remands_list'),
    path('remand/update/<int:prs_id>/', views.remand_update_view, name='update_remand'),
    path('remand/delete/<int:prs_id>/', views.remand_delete_view, name='delete_remand'),
    path('remand/<int:prs_id>/view/', views.remand_detail_view, name='remand_details'),

    # ___OFFENCE URLS___
    path('offence/add/', views.offence_create_view, name='add_offence'),
    path('offences/', views.offences_list_view, name='offences_list'),
    path('offence/delete/<int:offence_id>/', views.offence_delete_view, name='delete_offence'),

    # ___WARD URLS___
    path('ward/add/', views.ward_create_view, name='add_ward'),
    path('wards/', views.wards_list_view, name='wards_list'),
    path('ward/delete/<int:ward_id>/', views.ward_delete_view, name='delete_ward'),

    # ___CONVICT RELEASE___
    path("convict/<int:prs_id>/release/", views.release_convict_view, name="release_convict"),
    path("convict/<int:prs_id>/release/certificate/", views.release_certificate_view, name="release_certificate"),

    # ___REMAND RELEASE___
    path("remand/<int:prs_id>/discharge/", views.discharge_remand_view, name="discharge_remand"),
    path("remand/<int:prs_id>/discharge/certificate/", views.discharge_certificate_view, name="discharge_certificate"),

    # ___PHOTOS___
    path("<str:prisoner_type>/<int:prs_id>/photo/add/", views.add_photo_view, name="add_photo"),
    path("photo/delete/<int:photo_id>/", views.delete_photo_view, name="delete_photo"),

    # ___FINGERPRINTS___
    # path("<str:prisoner_type>/<int:prs_id>/fingerprint/add/", views.add_fingerprint_view, name="add_fingerprint"),

    # ___BODY MARKINGS___
    path("<str:prisoner_type>/<int:prs_id>/marking/add/", views.add_marking_view, name="add_marking"),

    # ___AUDIT LOG___
    path("<str:prisoner_type>/<int:prs_id>/audit/", views.prisoner_audit_view, name="prisoner_audit"),

    # ___SEARCH (NIN + Fingerprint)___
    path("search/", views.search_prisoners_view, name="search_prisoners"),

    # __INFOR___
    path("about/", views.about_view, name="about_us"),
    path("contact/", views.contact_view, name="contact_us"),

    # __TOTAL LOCK-UP___
    path("total-lockup/", views.total_lockup_view, name="total_lockup"),

    # __VISITATION & PUNISHMENT___
    path("punishments/", views.punishment_list_view, name="punishments_list"),
    path("punishments/add/<str:prisoner_type>/<int:prs_id>/", views.add_punishment, name="add_punishment"),
    path("punishments/prisoner/<str:prisoner_type>/<int:prs_id>/", views.prisoner_punishments_view,
         name="prisoner_punishments"),
    path("punishments/delete/<int:punishment_id>/", views.delete_punishment, name="delete_punishment"),

    path("visitations/", views.visitation_list_view, name="visitations_list"),
    path("visitations/add/<str:prisoner_type>/<int:prs_id>/", views.add_visitation, name="add_visitation"),
    path("visitations/prisoner/<str:prisoner_type>/<int:prs_id>/", views.prisoner_visitations_view,
         name="prisoner_visitations"),
    path("visitations/delete/<int:visitation_id>/", views.delete_visitation, name="delete_visitation"),

    # __ ACTIVE PRISONERS JSON__
    path("api/active-prisoners/", views.active_prisoners_json, name="active_prisoners_json"),

]
