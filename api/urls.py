from django.urls import path
from . import views
from .views.health import health_check

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("killtony/episodes/", views.VideoListView.as_view()),
    path("killtony/episodes/<slug:slug>/", views.VideoDetailView.as_view()),
    path("killtony/comedians/", views.ComedianListView.as_view()),
    path("killtony/comedians/<slug:slug>/", views.ComedianDetailView.as_view()),
    path("killtony/sets/", views.SetListView.as_view()),
    path("killtony/sets/<slug:slug>/", views.SetDetailView.as_view()),
    path("killtony/jokes/", views.BeatListView.as_view()),
    path("killtony/bits/", views.BitListView.as_view()),
    path("killtony/search/", views.NavSearchView.as_view()),
    path("killtony/plagiarism/", views.PlagiarismCheckView.as_view()),
]
