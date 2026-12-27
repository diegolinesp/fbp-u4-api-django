from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import PreferencesView, UserViewSet

router = DefaultRouter()
router.register('users', UserViewSet)

urlpatterns = router.urls + [
    path('users/<int:user_id>/preferences/', PreferencesView.as_view()),
]
