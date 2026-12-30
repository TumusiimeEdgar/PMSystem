import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import (
    Convict, Offence, Prison, PrisonerEvent, PrisonerPhoto, Punishment, Remand,
    Visitation, Ward,
)
from .permissions import ensure_role_groups


class StationSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.station = Prison.objects.create(prison_name="Station One", is_default=True)
        cls.other_station = Prison.objects.create(prison_name="Station Two")
        cls.ward = Ward.objects.create(ward_name="Ward A")
        cls.offence = Offence.objects.create(offence="Theft")
        cls.staff_user = User.objects.create_user(
            username="staff", password="test-password", is_staff=True
        )
        cls.regular_user = User.objects.create_user(
            username="regular", password="test-password"
        )
        roles = ensure_role_groups()
        cls.staff_user.groups.add(roles["Officer"])
        cls.admin_user = User.objects.create_user(
            username="admin", password="test-password", is_staff=True
        )
        cls.admin_user.groups.add(roles["Administrator"])
        cls.station_prisoner = Convict.objects.create(
            prisoner_number="P-001",
            name="Visible Record",
            son_of="Parent",
            court="Court A",
            sentence="One year",
            offence=cls.offence,
            ward_allocated=cls.ward,
            prison=cls.station,
        )
        cls.other_prisoner = Convict.objects.create(
            prisoner_number="P-002",
            name="Hidden Record",
            son_of="Parent",
            court="Court B",
            sentence="Two years",
            offence=cls.offence,
            ward_allocated=cls.ward,
            prison=cls.other_station,
        )

    def test_anonymous_users_are_redirected_to_login(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_non_staff_users_cannot_access_prisoner_records(self):
        self.client.force_login(self.regular_user)
        response = self.client.get(reverse("convicts_list"))
        self.assertEqual(response.status_code, 403)

    def test_staff_users_only_see_the_default_station(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse("convicts_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Visible Record")
        self.assertNotContains(response, "Hidden Record")

        detail = self.client.get(
            reverse("convict_details", args=[self.station_prisoner.prs_id])
        )
        self.assertEqual(detail.status_code, 200)
        self.assertNotContains(detail, 'id="delete"')

        detail = self.client.get(
            reverse("convict_details", args=[self.other_prisoner.prs_id])
        )
        self.assertEqual(detail.status_code, 404)

    def test_viewer_sees_records_without_mutation_controls(self):
        viewer = User.objects.create_user(
            username="viewer", password="test-password", is_staff=True
        )
        viewer.groups.add(ensure_role_groups()["Viewer"])
        self.client.force_login(viewer)

        response = self.client.get(
            reverse("convict_details", args=[self.station_prisoner.prs_id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="edit"')
        self.assertNotContains(response, 'id="delete"')
        self.assertNotContains(response, "Add Photo")
        self.assertNotContains(response, "Add Marking")
        self.assertNotContains(response, "Release</a>")

    def test_unpermitted_controls_are_hidden_from_staff_lists(self):
        viewer = User.objects.create_user(
            username="read-only", password="test-password", is_staff=True
        )
        viewer.groups.add(ensure_role_groups()["Viewer"])
        self.client.force_login(viewer)
        punishment = Punishment.objects.create(
            convict=self.station_prisoner,
            punishment_type="warning",
            details="Test",
            given_by="Officer",
        )

        punishment_page = self.client.get(reverse("punishments_list"))
        self.assertEqual(punishment_page.status_code, 200)
        self.assertNotContains(punishment_page, "Select Active Prisoner to Punish")
        self.assertNotContains(punishment_page, reverse(
            "delete_punishment", args=[punishment.punishment_id]
        ))

        offence_page = self.client.get(reverse("offences_list"))
        ward_page = self.client.get(reverse("wards_list"))
        self.assertNotContains(offence_page, "Add New Offence")
        self.assertNotContains(offence_page, reverse(
            "delete_offence", args=[self.offence.offence_id]
        ))
        self.assertNotContains(ward_page, "Add New Ward")
        self.assertNotContains(ward_page, reverse(
            "delete_ward", args=[self.ward.ward_id]
        ))

    def test_permission_denial_uses_the_friendly_error_page(self):
        self.client.force_login(self.regular_user)

        response = self.client.get(reverse("convicts_list"))

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Access Denied", status_code=403)
        self.assertContains(
            response,
            "You do not have permission to view this page or perform this action.",
            status_code=403,
        )

    def test_record_delete_endpoints_require_post(self):
        self.client.force_login(self.admin_user)
        punishment = Punishment.objects.create(
            convict=self.station_prisoner,
            punishment_type="warning",
            details="Test",
            given_by="Officer",
        )
        visitation = Visitation.objects.create(
            convict=self.station_prisoner,
            visitor_name="Visitor",
        )
        self.assertEqual(
            self.client.get(
                reverse("delete_punishment", args=[punishment.punishment_id])
            ).status_code,
            405,
        )
        self.assertEqual(
            self.client.get(
                reverse("delete_visitation", args=[visitation.visitation_id])
            ).status_code,
            405,
        )

    def test_prisoner_deletion_is_soft_and_remains_auditable(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse("delete_convict", args=[self.station_prisoner.prs_id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Convict.objects.filter(pk=self.station_prisoner.pk).exists())
        self.assertIsNotNone(
            Convict.all_objects.get(pk=self.station_prisoner.pk).deleted_at
        )
        audit = self.client.get(
            reverse("prisoner_audit", args=["convict", self.station_prisoner.prs_id])
        )
        self.assertEqual(audit.status_code, 200)
        self.assertContains(audit, "Record soft-deleted")

    def test_punishment_and_visitation_deletion_preserve_history(self):
        punishment = Punishment.objects.create(
            convict=self.station_prisoner,
            punishment_type="warning",
            details="Test",
            given_by="Officer",
        )
        visitation = Visitation.objects.create(
            convict=self.station_prisoner,
            visitor_name="Visitor",
        )

        punishment.delete()
        visitation.delete()

        self.assertFalse(Punishment.objects.filter(pk=punishment.pk).exists())
        self.assertFalse(Visitation.objects.filter(pk=visitation.pk).exists())
        self.assertIsNotNone(Punishment.all_objects.get(pk=punishment.pk).deleted_at)
        self.assertIsNotNone(Visitation.all_objects.get(pk=visitation.pk).deleted_at)
        self.assertEqual(
            PrisonerEvent.objects.filter(
                prisoner_id=self.station_prisoner.prs_id,
                action__in=("punishment_added", "visitation_added", "deleted"),
            ).count(),
            4,
        )

    def test_media_is_available_only_to_staff_at_the_assigned_station(self):
        with tempfile.TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
            photo = PrisonerPhoto.objects.create(
                prisoner_type="convict",
                prisoner_id=self.station_prisoner.prs_id,
                prisoner_number=self.station_prisoner.prisoner_number,
                image=SimpleUploadedFile("photo.jpg", b"station photo"),
            )
            other_photo = PrisonerPhoto.objects.create(
                prisoner_type="convict",
                prisoner_id=self.other_prisoner.prs_id,
                prisoner_number=self.other_prisoner.prisoner_number,
                image=SimpleUploadedFile("photo.jpg", b"other station photo"),
            )
            photo_url = reverse("private_media", args=[photo.image.name])
            other_photo_url = reverse("private_media", args=[other_photo.image.name])

            self.client.force_login(self.staff_user)
            media_response = self.client.get(photo_url)
            self.assertEqual(b"".join(media_response.streaming_content), b"station photo")
            self.assertEqual(self.client.get(other_photo_url).status_code, 404)
            photo.delete()
            self.assertTrue(
                PrisonerEvent.objects.filter(
                    prisoner_id=self.station_prisoner.prs_id,
                    action="deleted",
                    description="Photo soft-deleted",
                ).exists()
            )

    def test_development_registration_page_is_available(self):
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)

    def test_management_pages_use_the_shared_offcanvas_navigation(self):
        portal_admin = User.objects.create_superuser(
            username="portal-admin",
            email="portal-admin@example.test",
            password="test-password",
        )
        self.client.force_login(portal_admin)
        urls = (
            reverse("management_staff"),
            reverse("management_reports"),
            reverse("management_activity"),
            reverse("management_catalog", args=["ward"]),
            reverse("management_station"),
            reverse("management_about"),
        )

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content.count(b'id="sidebarOffcanvas"'), 1)
                self.assertNotContains(response, "portal-sidebar")

    def test_register_tables_expose_pagination_links(self):
        for index in range(11):
            suffix = f"{index:02d}"
            Offence.objects.create(offence=f"Offence {suffix}")
            Ward.objects.create(ward_name=f"Ward {suffix}")
            Convict.objects.create(
                prisoner_number=f"CV-{suffix}",
                name=f"Convict {suffix}",
                son_of="Parent",
                court="Court A",
                sentence="One year",
                offence=self.offence,
                ward_allocated=self.ward,
                prison=self.station,
            )
            Remand.objects.create(
                prisoner_number=f"RM-{suffix}",
                name=f"Remand {suffix}",
                son_of="Parent",
                court="Court A",
                offence=self.offence,
                ward_allocated=self.ward,
                prison=self.station,
            )

        self.client.force_login(self.admin_user)
        for url in (
            reverse("convicts_list"),
            reverse("remands_list"),
            reverse("offences_list"),
            reverse("wards_list"),
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "?page=2")


class EmptyStationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="root", email="root@example.test", password="safe-test-password"
        )

    def test_home_and_station_setup_work_without_a_station(self):
        self.client.force_login(self.admin)
        self.assertEqual(Prison.objects.count(), 0)
        dashboard = self.client.get(reverse("home"))
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "No operational station is configured")

        form_page = self.client.get(reverse("management_station"))
        self.assertEqual(form_page.status_code, 200)
        response = self.client.post(reverse("management_station"), {
            "prison_name": "New Station",
            "address": "Town",
            "telephone": "",
            "email": "",
        })
        self.assertEqual(response.status_code, 302)
        station = Prison.objects.get()
        self.assertTrue(station.is_default)
        self.assertEqual(station.prison_name, "New Station")

    def test_staff_roles_are_provisioned_without_auto_promoting_users(self):
        self.assertTrue(ensure_role_groups())
        user = User.objects.create_user(username="unassigned", password="test-password")
        self.client.force_login(user)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 403)
