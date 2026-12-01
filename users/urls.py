from django.urls import path
from users.views import SignUpView, SignInView, ActivateUserView, SignOutView

urlpatterns = [
    path('sign-up/', SignUpView.as_view(), name='sign-up'),
    path('sign-in/', SignInView.as_view(), name='sign-in'),
    path('activate/<int:user_id>/<str:token>/', ActivateUserView.as_view(), name='activate_user'),
    path('sign-out/', SignOutView.as_view(), name='sign-out'),
]
