from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from blog.models import Category, Comment, Post, User


class BlogPermissionsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username='writer')
        cls.reader = User.objects.create_user(username='reader')
        cls.post = Post.objects.create(
            author=cls.author, title='Дневник', text='Новая запись',
            category=Category.objects.create(title='Путешествия', slug='trip'),
            pub_date=timezone.now() - timedelta(days=1),
        )

    def test_scheduled_post_visible_only_to_author(self):
        self.post.pub_date = timezone.now() + timedelta(days=1)
        self.post.save(update_fields=['pub_date'])
        detail = reverse('blog:post_detail', args=[self.post.pk])
        profile = reverse('blog:profile', args=[self.author.username])
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertNotContains(self.client.get(profile), self.post.title)
        self.client.force_login(self.author)
        self.assertContains(self.client.get(detail), self.post.text)
        self.assertContains(self.client.get(profile), self.post.title)
        self.assertNotContains(self.client.get(reverse('blog:index')),
                               self.post.title)

    def test_post_author_cannot_change_another_users_comment(self):
        comment = Comment.objects.create(
            post=self.post, author=self.reader, text='Спасибо за рассказ!'
        )
        self.client.force_login(self.author)
        for action in ('edit_comment', 'delete_comment'):
            with self.subTest(action=action):
                url = reverse(f'blog:{action}', args=[self.post.pk, comment.pk])
                response = self.client.post(url, {'text': 'Чужая правка'})
                self.assertEqual(response.status_code, 404)
                comment.refresh_from_db()
                self.assertEqual(comment.text, 'Спасибо за рассказ!')
                self.assertEqual(comment.author, self.reader)

    def test_archive_is_private_and_reversible(self):
        post_id = self.post.pk
        detail = reverse('blog:post_detail', args=[post_id])
        archive = reverse('blog:archive')
        hide = reverse('blog:archive_post', args=[post_id])
        restore = reverse('blog:restore_post', args=[post_id])
        comment = Comment.objects.create(
            author=self.reader, post=self.post, text='Сохранить комментарий'
        )
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(hide).status_code, 405)
        self.assertRedirects(self.client.post(hide), archive)
        self.assertContains(self.client.get(archive), self.post.title)
        self.assertContains(self.client.get(detail), 'Восстановить')
        self.client.logout()
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.client.force_login(self.reader)
        for url in (reverse('blog:index'),
                    reverse('blog:profile', args=['writer']),
                    reverse('blog:category_posts', args=['trip']), archive):
            self.assertNotContains(self.client.get(url), self.post.title)
        self.assertEqual(self.client.post(restore).status_code, 404)
        self.assertEqual(self.client.post(hide).status_code, 404)
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertEqual(self.client.post(
            reverse('blog:add_comment', args=[post_id]), {'text': 'test'}
        ).status_code, 404)
        self.client.force_login(self.author)
        self.assertRedirects(self.client.post(restore), detail)
        self.client.logout()
        self.assertContains(self.client.get(detail), comment.text)

    def test_restore_does_not_override_moderation(self):
        self.client.force_login(self.author)
        args = [self.post.pk]
        self.client.post(reverse('blog:archive_post', args=args))
        Post.objects.filter(pk=self.post.pk).update(is_published=False)
        self.client.post(reverse('blog:restore_post', args=args))
        self.post.refresh_from_db()
        self.assertIsNone(self.post.archived_at)
        self.assertFalse(self.post.is_published)

    def test_draft_detail_is_private(self):
        self.post.is_published = False
        self.post.save()
        url = reverse('blog:post_detail', args=[self.post.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_comment_count_in_all_feeds(self):
        Comment.objects.create(post=self.post, author=self.reader, text='Да')
        for url in (reverse('blog:index'),
                    reverse('blog:profile', args=['writer']),
                    reverse('blog:category_posts', args=['trip'])):
            with self.subTest(url=url):
                page = self.client.get(url).context['page_obj']
                self.assertEqual(page[0].comment_count, 1)
