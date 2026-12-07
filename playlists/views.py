from django.shortcuts import get_object_or_404, render, redirect
import json
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from music_app.models import Album, Artist, Category, Song
from .models import Playlist, UserProfile
from .search_utils import search_songs
from django.db.models import Q
from .forms import PlaylistForm, UserRegistrationForm, UserLoginForm
from django.utils.http import url_has_allowed_host_and_scheme


def _safe_next(request):
    nxt = request.POST.get('next') or request.GET.get('next')
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return nxt
    return None


@login_required
def create_playlist(request):
    songs = Song.objects.select_related("artist")
    if request.method == "POST":
        playlist_name = (request.POST.get("playlist_name") or "").strip()
        if not playlist_name:
            return render(request, "create_playlist.html", {"songs": songs, "error": "Give your playlist a name."})
        playlist = Playlist.objects.create(
            name=playlist_name,
            description=request.POST.get("description", "").strip(),
            user=request.user,
        )
        selected = request.POST.getlist("selected_songs")
        if selected:
            playlist.songs.add(*Song.objects.filter(id__in=selected))
        messages.success(request, f'Created "{playlist.name}".')
        return redirect("playlist_detail", playlist_id=playlist.id)
    return render(request, "create_playlist.html", {"songs": songs})


@login_required
@require_POST
def delete_playlist(request, playlist_id):
    playlist = get_object_or_404(Playlist, id=playlist_id, user=request.user)
    playlist.delete()
    messages.info(request, f'Deleted "{playlist.name}".')
    return redirect("library_playlists")


@login_required
@require_POST
def remove_from_playlist(request, playlist_id, song_id):
    playlist = get_object_or_404(Playlist, id=playlist_id, user=request.user)
    playlist.songs.remove(song_id)
    return redirect("playlist_detail", playlist_id=playlist.id)


@login_required
def add_to_playlist(request):
    if request.method == "POST":
        data = json.loads(request.body)
        playlist = get_object_or_404(Playlist, id=data["playlist_id"], user=request.user)
        songs = Song.objects.filter(id__in=data["songs"])
        
        playlist.songs.add(*songs)
        return JsonResponse({"message": "Songs added successfully!"})

    return JsonResponse({"error": "Invalid request"}, status=400)



def playlist_detail(request, playlist_id):
    playlist = get_object_or_404(Playlist, id=playlist_id)
    songs = playlist.songs.select_related('artist', 'album')
    context = {
        'playlist': playlist,
        'songs': songs,
        'all_songs': Song.objects.select_related('artist').exclude(id__in=songs.values('id')),
    }
    return render(request, 'playlist_detail.html', context)


def user_playlists(request):
    search_query = request.GET.get('search', '')
    
    if search_query:
        # Search in song title, artist name, and album name
        songs = Song.objects.filter(
            Q(title__icontains=search_query) 
            # Q(artist__icontains=search_query) | 
            # Q(album__icontains=search_query)
        )
    else:
        songs = Song.objects.all()
    context = {
        'songs': Song.objects.select_related('artist', 'album').order_by('-play_count'),
        'new_songs': Song.objects.select_related('artist').order_by('-created_at')[:6],
        'playlists': Playlist.objects.prefetch_related('songs').order_by('-updated_at')[:8],
        'categories': Category.objects.all(),
        'artists': Artist.objects.all(),
        'albums': Album.objects.select_related('artist').order_by('-release_date'),
    }
    return render(request, 'song_list.html', context)

# @login_required
def liked_songs_view(request):
    if request.user.is_authenticated:
        liked_songs = Song.objects.filter(likes=request.user)
        playlists = Playlist.objects.filter(user=request.user)
    else:
        liked_songs = Song.objects.none()  # Empty queryset for anonymous users
        playlists = Playlist.objects.all()  # Show all playlists for anonymous users
    
    context = {
        'songs': liked_songs,
        'playlists': playlists,
        'categories': Category.objects.all(),
        'page_title': 'Liked Songs',
    }
    return render(request, 'liked_songs.html', context)

# @login_required(login_url='login') 
def library_view(request):
    if request.user.is_authenticated:
        playlists = Playlist.objects.filter(user=request.user)
    else:
        playlists = Playlist.objects.filter(user__username='demo')
    context = {
        'playlists': playlists.prefetch_related('songs'),
        'artists': Artist.objects.all(),
        'albums': Album.objects.select_related('artist'),
        'active_tab': 'all',
    }
    return render(request, 'library.html', context)


@login_required
def playlists_view(request):
    context = {
        'playlists': Playlist.objects.filter(user=request.user).prefetch_related('songs'),
        'active_tab': 'playlists',
    }
    return render(request, 'library_playlists.html', context)

# @login_required(login_url='login')
def podcasts_view(request):
    # Assuming podcasts are a type of content, filter songs that are podcasts
    # This is a placeholder - modify according to your actual data model
    podcasts = Song.objects.filter(categories__name='Podcast')
    context = {
        'podcasts': podcasts,
        'categories': Category.objects.all(),
        'active_tab': 'podcasts',
    }
    return render(request, 'library_podcasts.html', context)

# @login_required(login_url='login')
def artists_view(request):
    context = {
        'artists': Artist.objects.all(),
        'categories': Category.objects.all(),
        'active_tab': 'artists',
    }
    return render(request, 'library_artists.html', context)

# @login_required(login_url='login')
def albums_view(request):
    context = {
        'albums': Album.objects.all(),
        'categories': Category.objects.all(),
        'active_tab': 'albums',
    }
    return render(request, 'library_albums.html', context)

@login_required
def favorites_view(request):
    # Assuming songs can be liked by users
    liked_songs = Song.objects.filter(likes=request.user)
    context = {
        'songs': liked_songs,
        'categories': Category.objects.all(),
        'active_tab': 'favorites',
    }
    return render(request, 'library_favorites.html', context)

@login_required
def downloaded_view(request):
    # This is a placeholder - implement based on your downloaded content tracking
    # For example, if you have a Downloaded model or field
    downloaded_songs = Song.objects.filter(downloaded_by=request.user)
    context = {
        'songs': downloaded_songs,
        'categories': Category.objects.all(),
        'active_tab': 'downloaded',
    }
    return render(request, 'library_downloaded.html', context)


def search_list(request):
    search_query = request.GET.get('search', '')
    songs = search_songs(search_query)  # Call the search function

    context = {
        'songs': songs,
        'playlists': Playlist.objects.all(),
        'categories': Category.objects.all(),
    }

    return render(request, 'index.html', context)


@login_required
@require_POST
def add_song_to_playlist(request):
    playlist = get_object_or_404(Playlist, id=request.POST.get("playlist_id"), user=request.user)
    selected = request.POST.getlist("selected_songs")
    if selected:
        playlist.songs.add(*Song.objects.filter(id__in=selected))
        messages.success(request, f'Added to "{playlist.name}".')
    nxt = request.POST.get("next")
    if nxt and nxt.startswith("/"):
        return redirect(nxt)
    return redirect("playlist_detail", playlist_id=playlist.id)


def new_releases_view(request):
    songs = Song.objects.select_related('artist', 'album').order_by('-created_at')[:20]  # Get latest songs
    playlists = Playlist.objects.all()
    categories = Category.objects.all()
    
    context = {
        'songs': songs,
        'playlists': playlists,
        'categories': categories,
        'page_title': 'New Releases'
    }
    return render(request, 'new_releases.html', context)

def events_view(request):
    """Static sample listings so the page has something to show."""
    import datetime
    today = datetime.date.today()
    rows = [
        ("Neon Harbor", "The Electric Hall", "Berlin", 6, 35, "bg-gradient-to-br from-sky-600 to-cyan-400"),
        ("Mira Vale", "Paper Moon Lounge", "Lisbon", 13, 22, "bg-gradient-to-br from-violet-600 to-pink-400"),
        ("The Quiet Hours", "Blue Note Room", "New York", 20, 48, "bg-gradient-to-br from-amber-600 to-yellow-400"),
        ("Kofi Lane", "Sunset Arena", "Accra", 27, 30, "bg-gradient-to-br from-rose-600 to-orange-400"),
        ("Static Bloom", "Tide Gallery", "Reykjavik", 34, 18, "bg-gradient-to-br from-teal-700 to-emerald-400"),
        ("Neon Harbor", "Warehouse 9", "Tokyo", 41, 40, "bg-gradient-to-br from-indigo-600 to-sky-400"),
    ]
    events = []
    for artist, venue, city, days, price, bg in rows:
        d = today + datetime.timedelta(days=days)
        events.append({"artist": artist, "venue": venue, "city": city, "price": price, "bg": bg,
                       "month": d.strftime("%b"), "day": d.day})
    return render(request, 'events.html', {'events': events, 'page_title': 'Events'})


def for_you_view(request):
    songs = Song.objects.select_related('artist', 'album').order_by('?')
    playlists = Playlist.objects.all()
    categories = Category.objects.all()
    
    context = {
        'songs': songs,
        'playlists': playlists,
        'categories': categories,
        'page_title': 'For You'
    }
    return render(request, 'for_you.html', context)

# @login_required
@login_required
@require_POST
def like_song(request):
    song_id = request.POST.get('song_id')
    if not song_id:
        return JsonResponse({'success': False, 'error': 'No song ID provided'}, status=400)
    
    try:
        song = Song.objects.get(id=song_id)
        user = request.user
        
        # Toggle like status
        if user in song.likes.all():
            # User already liked the song, remove the like
            song.likes.remove(user)
            liked = False
        else:
            # User hasn't liked the song, add the like
            song.likes.add(user)
            liked = True
        
        # Get updated count for response
        likes_count = song.likes.count()
        
        return JsonResponse({
            'success': True,
            'liked': liked,
            'likes_count': likes_count
        })
    except Song.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Song not found'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500) 

def charts_view(request):
    # Use a regular order since play_count doesn't exist
    songs = Song.objects.select_related('artist', 'album').order_by('-play_count')[:20]
    playlists = Playlist.objects.all()
    categories = Category.objects.all()
    
    context = {
        'songs': songs,
        'playlists': playlists,
        'categories': categories,
        'page_title': 'Charts'
    }
    return render(request, 'charts.html', context)



# User Authentication Views
def user_signup(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            
            # Update user profile with additional info
            profile = user.profile
            profile.name = form.cleaned_data.get('name')
            profile.dob = form.cleaned_data.get('dob')
            profile.country = form.cleaned_data.get('country')
            if 'profile_image' in request.FILES:
                profile.profile_image = request.FILES['profile_image']
            profile.save()
            
            # Log the user in
            login(request, user)
            messages.success(request, "Welcome to Pulse!")
            return redirect(_safe_next(request) or 'user_playlists')
        else:
            for error in form.errors.values():
                messages.error(request, error)
    else:
        form = UserRegistrationForm()
    
    categories = Category.objects.all()
    return render(request, 'accounts/signup.html', {
        'form': form,
        'categories': categories,
        'page_title': 'Sign Up'
    })

def user_login(request):
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {user.username}!")
                return redirect(_safe_next(request) or 'user_playlists')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = UserLoginForm()
    
    categories = Category.objects.all()
    return render(request, 'accounts/login.html', {
        'form': form,
        'categories': categories,
        'page_title': 'Log In'
    })

def user_logout(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('user_playlists')

@login_required
def profile_view(request):
    categories = Category.objects.all()
    return render(request, 'accounts/profile.html', {
        'categories': categories,
        'page_title': 'My Profile'
    }) 