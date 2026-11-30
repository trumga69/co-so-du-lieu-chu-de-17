from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.http import HttpResponse
from django.urls import include, path

FAVICON_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
    "<rect width='32' height='32' rx='8' fill='#144D42'/>"
    "<path d='M9 23V9.5A2.5 2.5 0 0 1 11.5 7H23v18H11.5a2.5 2.5 0 0 1 0-5H23' "
    "fill='none' stroke='#F4C386' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/>"
    "</svg>"
)


def favicon_view(request):
    return HttpResponse(FAVICON_SVG, content_type="image/svg+xml")


urlpatterns = [
    path("favicon.ico", favicon_view, name="favicon"),
    path("admin/", admin.site.urls),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(redirect_authenticated_user=True),
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("library.urls")),
]
