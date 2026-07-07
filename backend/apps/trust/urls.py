from django.urls import path

from . import views

urlpatterns = [
    path("reports/", views.ReportCreateView.as_view(), name="report-create"),
    path("reports/mine/", views.MyReportsView.as_view(), name="report-mine"),
]
