from django.urls import path
from core.views import HomeView, SearchView, UserListView

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('search/', SearchView.as_view(), name='search'),
    path('users/', UserListView.as_view(), name='user-list'),
]
