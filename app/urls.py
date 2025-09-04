from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('analytics', views.analytics_view, name='analytics'),
    path('add-timelog/', views.add_timelog_view, name='add_timelog'),
    path('logs/',views.view_logs,name = "view_logs"),
    path('download-csv/', views.download_timelogs_csv, name='download_timelogs_csv'),
    path('bulk-upload-xlsx/', views.bulk_upload_logs, name='bulk_upload_logs'),
    path('download-template/', views.download_template, name='download_template'),
]
