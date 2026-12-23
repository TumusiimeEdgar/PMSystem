from django.urls import path, include
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='login', permanent=False)),
    # __USER__
    path('accounts/', include('django.contrib.auth.urls')),
    path('accounts/register/', views.register_view, name='register'),

    path('home/', views.home_view, name='home'),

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
]