"""
Tests for the driver setup flow messages.

:copyright: (c) 2026 by Unfolded Circle ApS.
:license: MPL-2.0, see LICENSE for more details.
"""

import asyncio
import json
import unittest
from typing import Any
from unittest.mock import AsyncMock, Mock, patch

from ucapi import (
    DriverSetupRequest,
    IntegrationAPI,
    IntegrationSetupError,
    RequestUserInput,
    SetupAction,
    SetupError,
    UserConfirmationResponse,
    UserDataResponse,
)
from ucapi.api import _WsContext

SETTINGS = [{"id": "pin", "label": {"en": "PIN"}, "field": {"text": {"value": ""}}}]

SETUP_DRIVER = ("setup_driver", {"setup_data": {"pin": "1"}})
USER_DATA = ("set_driver_user_data", {"input_values": {"pin": "1"}})
USER_CONFIRMATION = ("set_driver_user_data", {"confirm": True})
ALL_REQUESTS = (SETUP_DRIVER, USER_DATA, USER_CONFIRMATION)

ACKNOWLEDGE = {
    "kind": "resp",
    "req_id": 1,
    "code": 200,
    "msg": "result",
    "msg_data": {},
}


def _setup_change(msg_data: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": "event",
        "msg": "driver_setup_change",
        "msg_data": msg_data,
        "cat": "DEVICE",
    }


PROGRESS = _setup_change({"event_type": "SETUP", "state": "SETUP"})


def _input_page(**kwargs) -> dict[str, Any]:
    return _setup_change(
        {
            "event_type": "SETUP",
            "state": "WAIT_USER_ACTION",
            "require_user_action": {
                "input": {"title": {"en": "Enter PIN"}, "settings": SETTINGS}
            },
            **kwargs,
        }
    )


def _setup_error(error: str, **kwargs) -> dict[str, Any]:
    return _setup_change(
        {"event_type": "STOP", "state": "ERROR", "error": error, **kwargs}
    )


class TestSetupFlow(unittest.IsolatedAsyncioTestCase):
    """Test the messages sent to the Remote in the driver setup flow."""

    async def asyncSetUp(self):
        """Create an API instance with a mock client and without setup flow delays."""
        self.api = IntegrationAPI(asyncio.get_running_loop())
        self.ws = Mock()
        self.ctx = _WsContext(
            incoming=asyncio.Queue(), outgoing=asyncio.Queue(), pending={}
        )
        self.api._clients.add(self.ws)  # pylint: disable=protected-access
        # pylint: disable-next=protected-access
        self.api._ws_contexts[self.ws] = self.ctx
        sleep = patch("ucapi.api.asyncio.sleep", new_callable=AsyncMock)
        sleep.start()
        self.addCleanup(sleep.stop)

    def _sent(self) -> list[dict[str, Any]]:
        """Return the sent JSON messages."""
        messages = []
        while not self.ctx.outgoing.empty():
            messages.append(json.loads(self.ctx.outgoing.get_nowait()))
        return messages

    async def _request(
        self, request: tuple[str, dict[str, Any]], handler: AsyncMock
    ) -> list[dict[str, Any]]:
        """Process a request from the Remote and return the sent messages."""
        # pylint: disable=protected-access
        self.api._setup_handler = handler
        msg, msg_data = request
        await self.api._process_ws_message(
            self.ws, {"kind": "req", "id": 1, "msg": msg, "msg_data": msg_data}
        )
        return self._sent()

    async def _assert_sent(self, action: SetupAction, expected: dict[str, Any]) -> None:
        """Verify the messages of a setup action for all setup requests."""
        for request in ALL_REQUESTS:
            with self.subTest(request=request, action=action):
                self.assertEqual(
                    await self._request(request, AsyncMock(return_value=action)),
                    (
                        [ACKNOWLEDGE, expected]
                        if request == SETUP_DRIVER
                        and expected["msg_data"]["event_type"] == "STOP"
                        else [ACKNOWLEDGE, PROGRESS, expected]
                    ),
                )

    async def test_new_fields_are_not_sent_if_unset(self):
        """Messages without the new values are the same as in previous releases."""
        await self._assert_sent(RequestUserInput("Enter PIN", SETTINGS), _input_page())
        await self._assert_sent(SetupError(), _setup_error("OTHER"))
        await self._assert_sent(
            SetupError(IntegrationSetupError.NOT_FOUND), _setup_error("NOT_FOUND")
        )

    async def test_empty_error_message_is_not_sent(self):
        """An empty message must not replace the text of the Remote."""
        for empty in ("", {}):
            await self._assert_sent(
                SetupError(IntegrationSetupError.TIMEOUT, empty),
                _setup_error("TIMEOUT"),
            )
            await self._assert_sent(
                RequestUserInput("Enter PIN", SETTINGS, error_message=empty),
                _input_page(),
            )

    async def test_setup_error_with_message(self):
        """A string message is mapped to English, language texts are sent as is."""
        await self._assert_sent(
            SetupError(
                IntegrationSetupError.CONNECTION_REFUSED,
                "Host 10.0.0.5 unreachable on port 8443",
            ),
            _setup_error(
                "CONNECTION_REFUSED",
                error_message={"en": "Host 10.0.0.5 unreachable on port 8443"},
            ),
        )
        await self._assert_sent(
            SetupError(error_message={"en": "Failed", "de": "Fehlgeschlagen"}),
            _setup_error(
                "OTHER", error_message={"en": "Failed", "de": "Fehlgeschlagen"}
            ),
        )

    async def test_new_error_codes(self):
        """The new error codes are sent with their API names."""
        for code in (
            "DRIVER_UNAVAILABLE",
            "INVALID_INPUT",
            "ABORTED",
            "ALREADY_CONFIGURED",
            "NOT_SUPPORTED",
        ):
            await self._assert_sent(
                SetupError(IntegrationSetupError[code]), _setup_error(code)
            )

    async def test_rejected_input(self):
        """The input page can be requested again with an error."""
        await self._assert_sent(
            RequestUserInput(
                "Enter PIN", SETTINGS, IntegrationSetupError.INVALID_INPUT
            ),
            _input_page(error="INVALID_INPUT"),
        )
        await self._assert_sent(
            RequestUserInput(
                "Enter PIN",
                SETTINGS,
                IntegrationSetupError.INVALID_INPUT,
                {"en": "Wrong PIN", "de": "Falsche PIN"},
            ),
            _input_page(
                error="INVALID_INPUT",
                error_message={"en": "Wrong PIN", "de": "Falsche PIN"},
            ),
        )

    async def test_rejected_input_with_message_only(self):
        """An error message without an error code is sent as INVALID_INPUT."""
        await self._assert_sent(
            RequestUserInput("Enter PIN", SETTINGS, error_message="Wrong PIN"),
            _input_page(error="INVALID_INPUT", error_message={"en": "Wrong PIN"}),
        )

    async def test_handler_exception(self):
        """An exception in the setup handler is reported without its message."""
        messages = await self._request(
            USER_DATA, AsyncMock(side_effect=ValueError("x"))
        )

        self.assertEqual(messages, [ACKNOWLEDGE, PROGRESS, _setup_error("OTHER")])

    async def test_direct_calls(self):
        """The public methods can be called with and without the new parameters."""
        await self.api.driver_setup_error(self.ws)
        await self.api.driver_setup_error(self.ws, "TIMEOUT", "Too slow")
        await self.api.request_driver_setup_user_input(self.ws, "Enter PIN", SETTINGS)
        await self.api.request_driver_setup_user_input(
            self.ws,
            "Enter PIN",
            SETTINGS,
            IntegrationSetupError.INVALID_INPUT,
            "Wrong PIN",
        )

        self.assertEqual(
            self._sent(),
            [
                _setup_error("OTHER"),
                _setup_error("TIMEOUT", error_message={"en": "Too slow"}),
                _input_page(),
                _input_page(error="INVALID_INPUT", error_message={"en": "Wrong PIN"}),
            ],
        )

    async def test_handler_requests(self):
        """The setup handler receives the user interface language if available."""
        for request, expected in (
            (SETUP_DRIVER, DriverSetupRequest(False, {"pin": "1"})),
            (
                (
                    "setup_driver",
                    {"reconfigure": True, "setup_data": {}, "language": "de_CH"},
                ),
                DriverSetupRequest(True, {}, "de_CH"),
            ),
            (USER_DATA, UserDataResponse({"pin": "1"})),
            (USER_CONFIRMATION, UserConfirmationResponse(True)),
        ):
            with self.subTest(request=request):
                handler = AsyncMock(return_value=SetupError())
                await self._request(request, handler)
                handler.assert_awaited_once_with(expected)

        self.assertIsNone(DriverSetupRequest(False, {}).language)


if __name__ == "__main__":
    unittest.main()
