from django.urls import path

from . import views

app_name = 'blog'
urlpatterns = [
    path('archive/', views.archive, name='archive'),
    path('posts/<int:post_id>/archive/', views.archive_post,
         name='archive_post'),
    path('posts/<int:post_id>/restore/', views.archive_post,
         {'restore': True}, name='restore_post'),
    path('', views.index, name='index'),
    path('profile/<str:username>/', views.profile, name='profile'),
    path('edit_profile/', views.edit_profile, name='edit_profile'),
    path('category/<slug:category_slug>/', views.category_posts,
         name='category_posts'),
    path('posts/create/', views.save_post, name='create_post'),
    path('posts/<int:post_id>/', views.post_detail, name='post_detail'),
    path('posts/<int:post_id>/edit/', views.save_post, name='edit_post'),
    path('posts/<int:post_id>/delete/', views.delete_post, name='delete_post'),
    path('posts/<int:post_id>/comment/', views.add_comment, name='add_comment'),
    path('posts/<int:post_id>/edit_comment/<int:comment_id>/',
         views.change_comment, name='edit_comment'),
    path('posts/<int:post_id>/delete_comment/<int:comment_id>/',
         views.change_comment, {'delete': True}, name='delete_comment'),
]
