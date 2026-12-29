"""
Tests for media player entity.
"""

import unittest
from ucapi.media_player import (
    Attributes,
    BrowseMediaItem,
    Commands,
    Features,
    GroupMember,
    MediaClass,
    SearchMediaFilter,
)


class TestMediaPlayer(unittest.TestCase):
    """Media player tests."""

    def test_search_media_filter_media_classes(self):
        """Test SearchMediaFilter media_classes with standard and custom values."""
        # Test with standard MediaClass
        smf = SearchMediaFilter(media_classes=[MediaClass.ALBUM, MediaClass.TRACK])
        self.assertEqual(smf.media_classes, [MediaClass.ALBUM, MediaClass.TRACK])

        # Test with strings that match MediaClass
        smf = SearchMediaFilter(media_classes=["album", "track"])
        self.assertEqual(smf.media_classes, [MediaClass.ALBUM, MediaClass.TRACK])

        # Test with custom string values
        try:
            smf = SearchMediaFilter(media_classes=["custom_class", "another_one"])
            self.assertEqual(smf.media_classes, ["custom_class", "another_one"])
        except ValueError as e:
            self.fail(
                f"SearchMediaFilter raised ValueError for custom media classes: {e}"
            )

    def test_search_media_filter_mixed_classes(self):
        """Test SearchMediaFilter with a mix of MediaClass and custom strings."""
        try:
            smf = SearchMediaFilter(media_classes=[MediaClass.ALBUM, "custom_class"])
            self.assertEqual(smf.media_classes, [MediaClass.ALBUM, "custom_class"])
        except ValueError as e:
            self.fail(
                f"SearchMediaFilter raised ValueError for mixed media classes: {e}"
            )

    def test_search_media_filter_none(self):
        """Test SearchMediaFilter with None media_classes."""
        smf = SearchMediaFilter(media_classes=None)
        self.assertIsNone(smf.media_classes)

    def test_search_media_filter_from_dict(self):
        """Test SearchMediaFilter.from_dict with custom values."""
        data = {
            "media_classes": ["album", "custom_class"],
            "artist": "Some Artist",
            "album": "Some Album",
        }
        try:
            smf = SearchMediaFilter.from_dict(data)
            self.assertEqual(smf.media_classes, [MediaClass.ALBUM, "custom_class"])
            self.assertEqual(smf.artist, "Some Artist")
            self.assertEqual(smf.album, "Some Album")
        except ValueError as e:
            self.fail(
                f"SearchMediaFilter.from_dict raised ValueError for custom media classes: {e}"
            )

    def test_browse_media_item_validation_mandatory(self):
        """Test BrowseMediaItem mandatory field validation."""
        # Valid mandatory fields
        item = BrowseMediaItem(media_id="id1", title="Title")
        self.assertEqual(item.media_id, "id1")
        self.assertEqual(item.title, "Title")

        # media_id empty
        with self.assertRaisesRegex(
            ValueError, "media_id must be at least 1 characters"
        ):
            BrowseMediaItem(media_id="", title="Title")

        # media_id too long
        with self.assertRaisesRegex(
            ValueError, "media_id must be at most 255 characters"
        ):
            BrowseMediaItem(media_id="a" * 256, title="Title")

        # media_id wrong type
        with self.assertRaisesRegex(TypeError, "media_id must be str, got int"):
            BrowseMediaItem(media_id=123, title="Title")

        # title empty
        with self.assertRaisesRegex(ValueError, "title must be at least 1 characters"):
            BrowseMediaItem(media_id="id1", title="")

        # title too long
        with self.assertRaisesRegex(ValueError, "title must be at most 255 characters"):
            BrowseMediaItem(media_id="id1", title="a" * 256)

    def test_browse_media_item_validation_optional(self):
        """Test BrowseMediaItem optional field validation."""
        # subtitle
        with self.assertRaisesRegex(
            ValueError, "subtitle must be at least 1 characters"
        ):
            BrowseMediaItem(media_id="id1", title="Title", subtitle="")
        with self.assertRaisesRegex(
            ValueError, "subtitle must be at most 255 characters"
        ):
            BrowseMediaItem(media_id="id1", title="Title", subtitle="a" * 256)

        # artist
        with self.assertRaisesRegex(ValueError, "artist must be at least 1 characters"):
            BrowseMediaItem(media_id="id1", title="Title", artist="")
        with self.assertRaisesRegex(
            ValueError, "artist must be at most 255 characters"
        ):
            BrowseMediaItem(media_id="id1", title="Title", artist="a" * 256)

        # album
        with self.assertRaisesRegex(ValueError, "album must be at least 1 characters"):
            BrowseMediaItem(media_id="id1", title="Title", album="")
        with self.assertRaisesRegex(ValueError, "album must be at most 255 characters"):
            BrowseMediaItem(media_id="id1", title="Title", album="a" * 256)

        # media_class (only when it's a string)
        # Note: media class is allowed to be empty!
        BrowseMediaItem(media_id="id1", title="Title", media_class="")

        with self.assertRaisesRegex(
            ValueError, "media_class must be at most 255 characters"
        ):
            BrowseMediaItem(media_id="id1", title="Title", media_class="a" * 256)
        # Verify it accepts MediaClass enum without error
        BrowseMediaItem(media_id="id1", title="Title", media_class=MediaClass.ALBUM)

        # media_type (only when it's a string)
        # Note: media type is allowed to be empty!
        BrowseMediaItem(media_id="id1", title="Title", media_type="")

        with self.assertRaisesRegex(
            ValueError, "media_type must be at most 255 characters"
        ):
            BrowseMediaItem(media_id="id1", title="Title", media_type="a" * 256)

    def test_browse_media_item_validation_thumbnail(self):
        """Test BrowseMediaItem thumbnail field validation."""
        # Valid length
        BrowseMediaItem(media_id="id1", title="Title", thumbnail="a" * 32768)

        # Too short (empty)
        with self.assertRaisesRegex(
            ValueError, "thumbnail must be at least 1 characters"
        ):
            BrowseMediaItem(media_id="id1", title="Title", thumbnail="")

        # Too long
        with self.assertRaisesRegex(
            ValueError, "thumbnail must be at most 32768 characters"
        ):
            BrowseMediaItem(media_id="id1", title="Title", thumbnail="a" * 32769)

    def test_grouping_names(self):
        """Test the names of the speaker group feature, attributes and commands."""
        self.assertEqual("grouping", Features.GROUPING)
        self.assertEqual("group_members", Attributes.GROUP_MEMBERS)
        self.assertEqual("group_candidates", Attributes.GROUP_CANDIDATES)
        self.assertEqual("join", Commands.JOIN)
        self.assertEqual("unjoin", Commands.UNJOIN)
        self.assertEqual("set_group", Commands.SET_GROUP)

    def test_group_volume_names(self):
        """Test the names of the group volume features, attributes and commands."""
        self.assertEqual("group_volume", Features.GROUP_VOLUME)
        self.assertEqual("group_mute", Features.GROUP_MUTE)
        self.assertEqual("group_volume", Attributes.GROUP_VOLUME)
        self.assertEqual("group_muted", Attributes.GROUP_MUTED)
        self.assertEqual("group_volume", Commands.GROUP_VOLUME)
        self.assertEqual("group_volume_up", Commands.GROUP_VOLUME_UP)
        self.assertEqual("group_volume_down", Commands.GROUP_VOLUME_DOWN)
        self.assertEqual("group_mute_toggle", Commands.GROUP_MUTE_TOGGLE)
        self.assertEqual("group_mute", Commands.GROUP_MUTE)
        self.assertEqual("group_unmute", Commands.GROUP_UNMUTE)

    def test_transfer_playback_names(self):
        """Test the names of the playback transfer feature, attribute and command."""
        self.assertEqual("transfer_playback", Features.TRANSFER_PLAYBACK)
        self.assertEqual("transfer_sources", Attributes.TRANSFER_SOURCES)
        self.assertEqual("transfer_playback", Commands.TRANSFER_PLAYBACK)

    def test_group_member_fixed(self):
        """Test that the fixed field is only part of the item if it is set."""
        member = GroupMember("media_player.kitchen", fixed=True)
        data = {"entity_id": "media_player.kitchen", "fixed": True}
        self.assertEqual(data, member.to_dict())
        self.assertEqual(member, GroupMember.from_dict(data))

    def test_group_member_to_dict(self):
        """Test that an unset name is not part of the attribute item."""
        member = GroupMember("media_player.kitchen", "Kitchen")
        self.assertEqual(
            {"entity_id": "media_player.kitchen", "name": "Kitchen"}, member.to_dict()
        )

        member = GroupMember("media_player.kitchen")
        self.assertEqual({"entity_id": "media_player.kitchen"}, member.to_dict())

    def test_group_member_from_dict(self):
        """Test creating a GroupMember from a dictionary."""
        member = GroupMember.from_dict(
            {"entity_id": "media_player.kitchen", "name": "Kitchen"}
        )
        self.assertEqual(GroupMember("media_player.kitchen", "Kitchen"), member)

        member = GroupMember.from_dict({"entity_id": "media_player.kitchen"})
        self.assertIsNone(member.name)

    def test_group_member_validation(self):
        """Test the entity_id and name limits of a GroupMember."""
        GroupMember("media_player.kitchen", "x" * 64)

        with self.assertRaises(ValueError):
            GroupMember("")
        with self.assertRaises(ValueError):
            GroupMember("media_player.kitchen", "")
        with self.assertRaises(ValueError):
            GroupMember("media_player.kitchen", "x" * 65)
        with self.assertRaises(TypeError):
            GroupMember.from_dict({"name": "Kitchen"})


if __name__ == "__main__":
    unittest.main()
