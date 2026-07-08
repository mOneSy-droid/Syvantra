from django.urls import path

from . import views

urlpatterns = [
    path("payments/invoice/", views.CreateInvoiceView.as_view(), name="payments-invoice"),
    path("payments/transactions/", views.MyTransactionsView.as_view(), name="payments-transactions"),
    path("payments/webhook/<str:provider>/", views.ProviderWebhookView.as_view(), name="payments-webhook"),
]
