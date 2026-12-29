"""
API definitions.

:copyright: (c) 2023 by Unfolded Circle ApS.
:license: MPL-2.0, see LICENSE for more details.
"""

from dataclasses import dataclass
from enum import IntEnum, StrEnum
from typing import Any, Awaitable, Callable, TypeAlias


class DeviceStates(StrEnum):
    """Device states."""

    CONNECTED = "CONNECTED"
    CONNECTING = "CONNECTING"
    DISCONNECTED = "DISCONNECTED"
    ERROR = "ERROR"


class StatusCodes(IntEnum):
    """Response status codes."""

    OK = 200
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    NOT_FOUND = 404
    TIMEOUT = 408
    CONFLICT = 409
    SERVER_ERROR = 500
    NOT_IMPLEMENTED = 501
    SERVICE_UNAVAILABLE = 503


class IntegrationSetupError(StrEnum):
    """More detailed error reason for ``state: ERROR`` condition.

    ``INVALID_INPUT`` can also be used to let the user correct the input, see
    ``RequestUserInput``.

    Attention: ``DRIVER_UNAVAILABLE``, ``INVALID_INPUT``, ``ABORTED``,
    ``ALREADY_CONFIGURED`` and ``NOT_SUPPORTED`` require a Remote reporting API version
    ``0.55.1`` or newer. An older Remote drops the whole message if it contains one of
    these codes: only send them if the version returned by
    ``IntegrationAPI.get_version`` is new enough.

    A driver requiring these codes should declare ``"min_core_api": "0.55.1"`` or newer
    in its driver metadata. This is not yet checked at the moment, but a future release
    of the Remote core or this library will check it and refuse the connection.
    """

    NONE = "NONE"
    """No further error information available."""
    NOT_FOUND = "NOT_FOUND"
    """The device or service to set up could not be found."""
    CONNECTION_REFUSED = "CONNECTION_REFUSED"
    """The device or service could not be reached."""
    AUTHORIZATION_ERROR = "AUTHORIZATION_ERROR"
    """The device or service rejected the credentials or the pairing."""
    TIMEOUT = "TIMEOUT"
    """An operation against the device or service timed out."""
    DRIVER_UNAVAILABLE = "DRIVER_UNAVAILABLE"
    """The integration driver is not running or not connected.

    Set by the Remote, a driver has no reason to send it. Requires API version 0.55.1.
    """
    INVALID_INPUT = "INVALID_INPUT"
    """The data provided by the user was rejected. Requires API version 0.55.1."""
    ABORTED = "ABORTED"
    """The setup was stopped by a client.

    Set by the Remote, a driver has no reason to send it. Requires API version 0.55.1.
    """
    ALREADY_CONFIGURED = "ALREADY_CONFIGURED"
    """An integration instance already exists and no reconfiguration was requested.

    Requires API version 0.55.1.
    """
    NOT_SUPPORTED = "NOT_SUPPORTED"
    """The driver does not support the requested operation, e.g. reconfiguration.

    Requires API version 0.55.1.
    """
    OTHER = "OTHER"
    """Any other error. Use an error message to say what happened."""


# Does WsMessages need to be public?
class WsMessages(StrEnum):
    """WebSocket request messages from Remote Two/3."""

    AUTHENTICATION = "authentication"
    GET_DRIVER_VERSION = "get_driver_version"
    GET_DEVICE_STATE = "get_device_state"
    GET_AVAILABLE_ENTITIES = "get_available_entities"
    GET_ENTITY_STATES = "get_entity_states"
    SUBSCRIBE_EVENTS = "subscribe_events"
    UNSUBSCRIBE_EVENTS = "unsubscribe_events"
    ENTITY_COMMAND = "entity_command"
    GET_DRIVER_METADATA = "get_driver_metadata"
    SETUP_DRIVER = "setup_driver"
    SET_DRIVER_USER_DATA = "set_driver_user_data"
    BROWSE_MEDIA = "browse_media"
    SEARCH_MEDIA = "search_media"


# Does WsMsgEvents need to be public?
class WsMsgEvents(StrEnum):
    """WebSocket event messages from Remote Two/3."""

    CONNECT = "connect"
    DISCONNECT = "disconnect"
    ENTER_STANDBY = "enter_standby"
    EXIT_STANDBY = "exit_standby"
    DRIVER_VERSION = "driver_version"
    DEVICE_STATE = "device_state"
    AVAILABLE_ENTITIES = "available_entities"
    ENTITY_STATES = "entity_states"
    ENTITY_CHANGE = "entity_change"
    ENTITY_AVAILABLE = "entity_available"
    ENTITY_REMOVED = "entity_removed"
    DRIVER_METADATA = "driver_metadata"
    DRIVER_SETUP_CHANGE = "driver_setup_change"
    ABORT_DRIVER_SETUP = "abort_driver_setup"
    ASSISTANT_EVENT = "assistant_event"
    MEDIA_BROWSE = "media_browse"
    MEDIA_SEARCH = "media_search"


class Events(StrEnum):
    """Internal library events.

    All event parameters are named parameters and optional.
    """

    CLIENT_CONNECTED = "client_connected"
    """WebSocket client connected.

    Named parameters:

    - websocket: WebSocket client connection
    """
    CLIENT_DISCONNECTED = "client_disconnected"
    """WebSocket client disconnected.

    Named parameters:

    - websocket: WebSocket client connection
    """
    ENTITY_ATTRIBUTES_UPDATED = "entity_attributes_updated"
    """Entity attributes updated.

    Named parameters:

    - entity_id: entity identifier
    - entity_type: entity type
    - attributes: updated attributes"""
    ENTITY_AVAILABLE = "entity_available"
    """Entity added or updated in available entities.

    Parameters:

    - entity: Entity instance"""
    ENTITY_REMOVED = "entity_removed"
    """Entity removed from available entities.

    Parameters:

    - entity: Entity instance"""
    SUBSCRIBE_ENTITIES = "subscribe_entities"
    """Integration API `subscribe_events` message.

    Named parameters:

    - entity_ids: list of entity IDs to subscribe to
    - websocket: WebSocket client connection
    """
    UNSUBSCRIBE_ENTITIES = "unsubscribe_entities"
    """Integration API `unsubscribe_events` message.

    Named parameters:

    - entity_ids: list of entity IDs to unsubscribe
    - websocket: WebSocket client connection
    """
    CONNECT = "connect"
    """Integration-API `connect` event message.

    Named parameters:

    - websocket: WebSocket client connection
    """
    DISCONNECT = "disconnect"
    """Integration-API `disconnect` event message.

    Named parameters:

    - websocket: WebSocket client connection
    """
    ENTER_STANDBY = "enter_standby"
    """Integration-API `enter_standby` event message.

    Named parameters:

    - websocket: WebSocket client connection
    """
    EXIT_STANDBY = "exit_standby"
    """Integration-API `exit_standby` event message.

    Named parameters:

    - websocket: WebSocket client connection
    """


# Does EventCategory need to be public?
class EventCategory(StrEnum):
    """Event categories."""

    DEVICE = "DEVICE"
    ENTITY = "ENTITY"


class SetupDriver:
    """Driver setup request base class."""


@dataclass
class DriverSetupRequest(SetupDriver):
    """
    Start driver setup.

    If a driver includes a ``setup_data_schema`` object in its driver metadata, it
    enables the dynamic driver setup process. The setup process can be a simple
    "start-confirm-done" between the Remote Two/3 and the integration driver, or a fully
    dynamic, multistep process with user interactions, where the user has to provide
    additional data or select different options.

    If the initial setup page contains input fields and not just text, the input values
    are returned in the ``setup_data`` dictionary. The key is the input field
    identifier, value contains the input value.

    The optional ``language`` is the language code of the user interface driving the
    setup, for example ``en`` or ``de_CH``. The texts of the setup pages and error
    messages should be returned in this language, with an optional ``en`` fallback.
    A Remote reporting an API version below ``0.55.1`` may not send it.
    """

    reconfigure: bool
    setup_data: dict[str, str]
    language: str | None = None


@dataclass
class UserDataResponse(SetupDriver):
    """
    Provide requested driver setup data to the integration driver in a setup process.

    The ``input_values`` dictionary contains the user input data. The key is the input
    field identifier, value contains the input value.
    """

    input_values: dict[str, str]


@dataclass
class UserConfirmationResponse(SetupDriver):
    """
    Provide user confirmation response to the integration driver in a setup process.

    The ``confirm`` field is set to ``true`` if the user had to perform an action like
    pressing a button on a device and then confirms the action with continuing the
    setup process.
    """

    confirm: bool


@dataclass
class AbortDriverSetup(SetupDriver):
    """
    Abort notification.

    - ``error == OTHER``: the user cancelled the setup flow.
    - ``error == TIMEOUT``: timeout occurred, most likely because of no user input.
    """

    error: IntegrationSetupError


class SetupAction:
    """Setup action response base class."""


@dataclass
class RequestUserInput(SetupAction):
    """
    Setup action to request user input.

    If the data provided by the user is not acceptable, for example a wrong PIN or
    address, the input page can be requested again with an error. The setup continues,
    and the user can correct the input:

    - ``error``: ``IntegrationSetupError.INVALID_INPUT``. This is also the default if
      only an ``error_message`` is set.
    - ``error_message``: optional message shown to the user with the page, see
      ``SetupError``.

    Attention: showing an error with the page requires a Remote reporting API version
    ``0.55.1`` or newer. An older Remote drops the whole message if it contains
    ``INVALID_INPUT``, and ends the setup with any other error. See
    ``IntegrationSetupError`` about checking the version and ``min_core_api``.
    """

    title: str | dict[str, str]
    settings: list[dict[str, Any]]
    error: IntegrationSetupError | None = None
    error_message: str | dict[str, str] | None = None


@dataclass
class RequestUserConfirmation(SetupAction):
    """Setup action to request a user confirmation."""

    title: str | dict[str, str]
    header: str | dict[str, str] | None = None
    image: str | None = None
    footer: str | dict[str, str] | None = None


@dataclass
class SetupError(SetupAction):
    """
    Setup action to abort setup process due to an error.

    The optional ``error_message`` is shown to the user and should be used if the driver
    knows more than the ``error_type`` can tell, for example "Host 10.0.0.5 unreachable
    on port 8443". It is plain text without Markdown: either a dictionary with language
    codes as keys, or a string for an English text. The Remote stores at most 20
    languages and truncates texts longer than 500 characters.

    The error message requires a Remote reporting API version ``0.55.1`` or newer, an
    older Remote ignores it.
    """

    error_type: IntegrationSetupError = IntegrationSetupError.OTHER
    error_message: str | dict[str, str] | None = None


class SetupComplete(SetupAction):
    """Setup action to complete a successful setup process."""


CommandHandler: TypeAlias = Callable[
    [Any, str, dict[str, Any] | None, Any | None], Awaitable[StatusCodes]
]
"""Entity command handler signature.

Parameters:

- entity: entity instance
- cmd_id: command identifier
- params: optional command parameters
- websocket: optional client connection for sending directed events

Returns: status code
"""


SetupHandler: TypeAlias = Callable[[SetupDriver], Awaitable[SetupAction]]


# ---------------------------------------------------------------------------
# Assistant event message definitions
# ---------------------------------------------------------------------------


class AssistantEventType(StrEnum):
    """Type discriminator for assistant event messages."""

    READY = "ready"
    STT_RESPONSE = "stt_response"
    TEXT_RESPONSE = "text_response"
    SPEECH_RESPONSE = "speech_response"
    FINISHED = "finished"
    ERROR = "error"


class AssistantErrorCode(StrEnum):
    """Error codes for assistant processing."""

    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    INVALID_AUDIO = "INVALID_AUDIO"
    NO_TEXT_RECOGNIZED = "NO_TEXT_RECOGNIZED"
    INTENT_FAILED = "INTENT_FAILED"
    TTS_FAILED = "TTS_FAILED"
    TIMEOUT = "TIMEOUT"
    UNEXPECTED_ERROR = "UNEXPECTED_ERROR"


@dataclass
class AssistantSttResponse:
    """Transcription result of the user's speech input."""

    text: str


@dataclass
class AssistantTextResponse:
    """Textual response and success flag for the processed command."""

    success: bool
    text: str


@dataclass
class AssistantSpeechResponse:
    """Reference to a TTS audio response provided by the integration driver."""

    url: str
    mime_type: str


@dataclass
class AssistantError:
    """Error detail for a failed assistant processing attempt."""

    code: AssistantErrorCode
    message: str


AssistantEventData: TypeAlias = (
    AssistantSttResponse
    | AssistantTextResponse
    | AssistantSpeechResponse
    | AssistantError
)


@dataclass
class AssistantEvent:
    """Assistant event payload sent via the ``assistant_event`` message.

    This payload is emitted by the integration driver to start the audio stream and
    to provide optional feedback about voice command processing and outcome.
    """

    type: AssistantEventType
    entity_id: str
    session_id: int
    data: AssistantEventData | None = None


@dataclass(frozen=True)
class Paging:
    """
    Paging options.

    Attributes:
        page (int):
            Page number, 1-based.
        limit (int):
            Number of items returned per page.
    """

    page: int = 1
    limit: int = 10

    DEFAULT_PAGE = 1
    DEFAULT_LIMIT = 10

    def __post_init__(self):
        """Validate fields."""
        if self.page < 1:
            raise ValueError(f"Invalid page: {self.page}. Must be >= 1.")
        if not 1 <= self.limit <= 1000:
            raise ValueError(
                f"Invalid limit: {self.limit}. Must be between 1 and 1000."
            )

    @property
    def offset(self) -> int:
        """Calculate 0-based start offset."""
        return self.limit * (self.page - 1)

    @classmethod
    def from_dict(cls, data: dict) -> "Paging":
        """Construct from a raw dictionary (e.g., from JSON)."""
        return cls(
            page=data.get("page", cls.DEFAULT_PAGE),
            limit=data.get("limit", cls.DEFAULT_LIMIT),
        )


@dataclass(frozen=True)
class Pagination:
    """
    Pagination metadata returned by the client.

    Attributes:
        page (int):
            Current page number, 1-based. Must correspond to the requested page.
        limit (int):
            Number of items returned in this page.
        count (int|None):
            Optional if known: Total number of available items across all pages.
    """

    page: int
    limit: int
    count: int | None = None

    def __post_init__(self):
        """Validate fields."""
        if self.page < 1:
            raise ValueError("page must be >= 1")
        if not 0 <= self.limit <= 1000:
            raise ValueError(
                f"Invalid limit: {self.limit}. Must be between 0 and 1000."
            )
        if self.count is not None and self.count < 0:
            raise ValueError("count cannot be negative")
