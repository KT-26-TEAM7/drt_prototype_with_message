from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest import mock

from bridge import notify
from bridge.config import settings as bridge_settings
from main_server.care_bridge import CareCallBridge


class CareBridgeDemoNotificationTest(unittest.TestCase):
    RESERVATION = {
        "tracking_url": "https://tracking.invalid/vehicle",
        "tracking_message": "DRT 예약 완료\nhttps://tracking.invalid/vehicle",
    }
    PLAN = {
        "boarding": {"name": "테스트 승차장"},
        "destination": {"name": "테스트 목적지"},
    }

    def _bridge(self) -> CareCallBridge:
        bridge = CareCallBridge.__new__(CareCallBridge)
        bridge.sms_sender = notify.RecordingSmsSender()
        bridge.profiles = SimpleNamespace(
            get=lambda _user_id: SimpleNamespace(
                name="테스트 이용자",
                contact="profile-elder",
                guardian_contact="profile-guardian",
            )
        )
        return bridge

    def _notify(self, *, enabled: bool, guardian_phone: str):
        session = SimpleNamespace(user_id="demo-user", elder_phone=None)
        with (
            mock.patch.object(bridge_settings, "demo_elder_phone", "demo-elder"),
            mock.patch.object(bridge_settings, "demo_guardian_phone", guardian_phone),
            mock.patch.object(bridge_settings, "demo_guardian_notify_enabled", enabled),
        ):
            bridge = self._bridge()
            bridge._notify(session, self.RESERVATION, self.PLAN)
            return bridge.sms_sender.sent

    def test_demo_guardian_notify_false_sends_only_elder(self):
        messages = self._notify(enabled=False, guardian_phone="demo-guardian")
        self.assertEqual([message.role for message in messages], [notify.ROLE_ELDER])

    def test_demo_guardian_notify_true_sends_elder_and_guardian(self):
        messages = self._notify(enabled=True, guardian_phone="demo-guardian")
        self.assertEqual(
            [message.role for message in messages],
            [notify.ROLE_ELDER, notify.ROLE_GUARDIAN],
        )


class SmsSenderSelectionTest(unittest.TestCase):
    def test_missing_clawops_setting_selects_recording_sender(self):
        bridge = CareCallBridge.__new__(CareCallBridge)
        with (
            mock.patch.object(bridge_settings, "clawops_api_key", ""),
            mock.patch.object(bridge_settings, "clawops_account_id", "account-present"),
            mock.patch.object(bridge_settings, "clawops_from_number", "sender-present"),
            mock.patch("builtins.print") as print_mock,
        ):
            sender = bridge._build_sms_sender()

        self.assertIsInstance(sender, notify.RecordingSmsSender)
        print_mock.assert_called_once_with(
            "RecordingSmsSender active: missing CLAWOPS_API_KEY",
            flush=True,
        )


if __name__ == "__main__":
    unittest.main()
