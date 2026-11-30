from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("books/", views.book_list, name="book_list"),
    path("books/create/", views.book_create, name="book_create"),
    path("books/<int:pk>/", views.book_detail, name="book_detail"),
    path("books/<int:pk>/edit/", views.book_edit, name="book_edit"),
    path("books/<int:pk>/delete/", views.book_delete, name="book_delete"),
    path("books/<int:book_pk>/copies/create/", views.copy_create, name="copy_create"),
    path("copies/<int:pk>/edit/", views.copy_edit, name="copy_edit"),
    path("copies/<int:pk>/delete/", views.copy_delete, name="copy_delete"),
    path("members/", views.member_list, name="member_list"),
    path("members/create/", views.member_create, name="member_create"),
    path("members/<int:pk>/edit/", views.member_edit, name="member_edit"),
    path("members/<int:pk>/delete/", views.member_delete, name="member_delete"),
    path("loans/", views.loan_list, name="loan_list"),
    path("loans/create/", views.loan_create, name="loan_create"),
    path("loans/<int:pk>/", views.loan_detail, name="loan_detail"),
    path("loans/<int:pk>/return/<int:item_pk>/", views.loan_return_item, name="loan_return_item"),
    path("catalog/", views.catalog_manage, name="catalog_manage"),
    path("reports/", views.reports, name="reports"),
    path("my-loans/", views.my_loans, name="my_loans"),
    path("chapter17/", views.chapter17_demo, name="chapter17_demo"),
]
