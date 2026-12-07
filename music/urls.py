from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path, re_path

from .media import serve_media


def redirect_to_songs(request):
    return redirect("song_list")


urlpatterns = [
    path("", include("playlists.urls")),
    path("songs/", include("music_app.urls")),
    path("home/", redirect_to_songs, name="home_redirect"),
    path("admin/", admin.site.urls),
    # Uploaded audio and artwork. Served by Django so the demo runs on a single
    # Render web service; use object storage for real traffic.
    re_path(r"^media/(?P<path>.*)$", serve_media),
]
