from playlists.models import Playlist

from .models import Category


def sidebar(request):
    """Genres, playlists and liked-song ids for the app shell."""
    liked_ids = set()
    if request.user.is_authenticated:
        mine = Playlist.objects.filter(user=request.user)
        liked_ids = set(request.user.liked_songs.values_list("id", flat=True))
    else:
        mine = Playlist.objects.filter(user__username="demo")
    return {
        "nav_genres": Category.objects.all(),
        "nav_playlists": mine,
        "liked_ids": liked_ids,
    }
