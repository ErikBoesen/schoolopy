import json
import unittest
from unittest.mock import patch

import requests

import schoolopy


def _make_response(payload, status_code=200):
    response = requests.Response()
    response.status_code = status_code
    response._content = json.dumps(payload).encode('utf-8')
    response.url = 'https://api.schoology.com/v1/test'
    return response


class TestPostPutJsonPayloads(unittest.TestCase):
    def setUp(self):
        self.auth = schoolopy.Auth('test_key', 'test_secret')
        self.sc = schoolopy.Schoology(self.auth)

    def _capture_request(self, response_payload, call_fn):
        captured = {}

        def fake_send(prepared_request, **kwargs):
            captured['method'] = prepared_request.method
            captured['url'] = prepared_request.url
            captured['body'] = prepared_request.body
            return _make_response(response_payload)

        with patch.object(self.auth.oauth, 'send', side_effect=fake_send):
            result = call_fn()

        body = captured['body']
        if isinstance(body, bytes):
            body = body.decode('utf-8')
        captured['parsed_json'] = json.loads(body)
        return result, captured

    def test_create_message_with_string_recipient_ids(self):
        msg = schoolopy.Message({
            'subject': 'Hello',
            'message': 'Test body',
            'recipient_ids': '12345',
        })
        result, req = self._capture_request(
            {'id': 1, 'subject': 'Hello'},
            lambda: self.sc.create_message(msg),
        )
        self.assertEqual(req['method'], 'POST')
        self.assertEqual(req['parsed_json'], {
            'subject': 'Hello',
            'message': 'Test body',
            'recipient_ids': '12345',
        })
        self.assertEqual(result['id'], 1)

    def test_create_message_with_list_of_string_recipient_ids_does_not_mutate(self):
        recipients = ['111', '222']
        msg = schoolopy.Message({
            'subject': 'Hello',
            'message': 'Test body',
            'recipient_ids': recipients,
        })
        _, req = self._capture_request(
            {'id': 2},
            lambda: self.sc.create_message(msg),
        )
        self.assertEqual(req['parsed_json'], {
            'subject': 'Hello',
            'message': 'Test body',
            'recipient_ids': '111,222',
        })
        self.assertEqual(msg.recipient_ids, ['111', '222'])

    def test_create_message_with_list_of_int_recipient_ids_does_not_mutate(self):
        msg = schoolopy.Message({
            'subject': 'Hello',
            'message': 'Test body',
            'recipient_ids': [111, 222],
        })
        _, req = self._capture_request(
            {'id': 3},
            lambda: self.sc.create_message(msg),
        )
        self.assertEqual(req['parsed_json'], {
            'subject': 'Hello',
            'message': 'Test body',
            'recipient_ids': '111,222',
        })
        self.assertEqual(msg.recipient_ids, [111, 222])

    def test_create_message_with_single_int_recipient_id_does_not_mutate(self):
        msg = schoolopy.Message({
            'subject': 'Hello',
            'message': 'Test body',
            'recipient_ids': 12345,
        })
        _, req = self._capture_request(
            {'id': 4},
            lambda: self.sc.create_message(msg),
        )
        self.assertEqual(req['parsed_json'], {
            'subject': 'Hello',
            'message': 'Test body',
            'recipient_ids': '12345',
        })
        self.assertEqual(msg.recipient_ids, 12345)

    def test_send_message_with_int_user_ids(self):
        _, req = self._capture_request(
            {'id': 5},
            lambda: self.sc.send_message('Subj', 'Body', [10, 20]),
        )
        self.assertEqual(req['method'], 'POST')
        self.assertEqual(req['parsed_json'], {
            'subject': 'Subj',
            'message': 'Body',
            'recipient_ids': '10,20',
        })

    def test_create_message_with_plain_dict_and_tuple_recipient_ids(self):
        msg = {
            'subject': 'Hello',
            'message': 'Plain dict body',
            'recipient_ids': (111, '222'),
        }
        _, req = self._capture_request(
            {'id': 6},
            lambda: self.sc.create_message(msg),
        )
        self.assertEqual(req['parsed_json'], {
            'subject': 'Hello',
            'message': 'Plain dict body',
            'recipient_ids': '111,222',
        })
        self.assertEqual(msg['recipient_ids'], (111, '222'))

    def test_single_model_post_and_put_siblings(self):
        cases = [
            ('create_school', 'POST', lambda: self.sc.create_school(schoolopy.School({'title': 'S'}))),
            ('edit_school', 'PUT', lambda: self.sc.edit_school(1, schoolopy.School({'title': 'S'}))),
            ('create_building', 'POST', lambda: self.sc.create_building(1, schoolopy.Building({'title': 'B'}))),
            ('create_section_enrollment', 'POST', lambda: self.sc.create_section_enrollment(schoolopy.Enrollment({'uid': 1}), 10)),
            ('create_group_enrollment', 'POST', lambda: self.sc.create_group_enrollment(schoolopy.Enrollment({'uid': 1}), 10)),
            ('create_district_event', 'POST', lambda: self.sc.create_district_event(schoolopy.Event({'title': 'E'}), 1)),
            ('create_school_event', 'POST', lambda: self.sc.create_school_event(schoolopy.Event({'title': 'E'}), 1)),
            ('create_user_event', 'POST', lambda: self.sc.create_user_event(schoolopy.Event({'title': 'E'}), 1)),
            ('create_section_event', 'POST', lambda: self.sc.create_section_event(schoolopy.Event({'title': 'E'}), 1)),
            ('create_group_event', 'POST', lambda: self.sc.create_group_event(schoolopy.Event({'title': 'E'}), 1)),
            ('update_district_event', 'PUT', lambda: self.sc.update_district_event(schoolopy.Event({'id': 2, 'title': 'E'}), 2, 1)),
            ('update_school_event', 'PUT', lambda: self.sc.update_school_event(schoolopy.Event({'id': 2, 'title': 'E'}), 2, 1)),
            ('update_user_event', 'PUT', lambda: self.sc.update_user_event(schoolopy.Event({'id': 2, 'title': 'E'}), 2, 1)),
            ('update_section_event', 'PUT', lambda: self.sc.update_section_event(schoolopy.Event({'id': 2, 'title': 'E'}), 2, 1)),
            ('update_group_event', 'PUT', lambda: self.sc.update_group_event(schoolopy.Event({'id': 2, 'title': 'E'}), 2, 1)),
            ('create_district_blog_post', 'POST', lambda: self.sc.create_district_blog_post(schoolopy.BlogPost({'title': 'P'}), 1)),
            ('create_school_blog_post', 'POST', lambda: self.sc.create_school_blog_post(schoolopy.BlogPost({'title': 'P'}), 1)),
            ('create_user_blog_post', 'POST', lambda: self.sc.create_user_blog_post(schoolopy.BlogPost({'title': 'P'}), 1)),
            ('create_section_blog_post', 'POST', lambda: self.sc.create_section_blog_post(schoolopy.BlogPost({'title': 'P'}), 1)),
            ('create_group_blog_post', 'POST', lambda: self.sc.create_group_blog_post(schoolopy.BlogPost({'title': 'P'}), 1)),
            ('update_district_blog_post', 'PUT', lambda: self.sc.update_district_blog_post(schoolopy.BlogPost({'id': 2, 'title': 'P'}), 1)),
            ('update_school_blog_post', 'PUT', lambda: self.sc.update_school_blog_post(schoolopy.BlogPost({'id': 2, 'title': 'P'}), 1)),
            ('update_user_blog_post', 'PUT', lambda: self.sc.update_user_blog_post(schoolopy.BlogPost({'id': 2, 'title': 'P'}), 1)),
            ('update_section_blog_post', 'PUT', lambda: self.sc.update_section_blog_post(schoolopy.BlogPost({'id': 2, 'title': 'P'}), 1)),
            ('update_group_blog_post', 'PUT', lambda: self.sc.update_group_blog_post(schoolopy.BlogPost({'id': 2, 'title': 'P'}), 1)),
            ('create_district_blog_post_comment', 'POST', lambda: self.sc.create_district_blog_post_comment(schoolopy.BlogPostComment({'comment': 'C'}), 2, 1)),
            ('create_school_blog_post_comment', 'POST', lambda: self.sc.create_school_blog_post_comment(schoolopy.BlogPostComment({'comment': 'C'}), 2, 1)),
            ('create_user_blog_post_comment', 'POST', lambda: self.sc.create_user_blog_post_comment(schoolopy.BlogPostComment({'comment': 'C'}), 2, 1)),
            ('create_section_blog_post_comment', 'POST', lambda: self.sc.create_section_blog_post_comment(schoolopy.BlogPostComment({'comment': 'C'}), 2, 1)),
            ('create_group_blog_post_comment', 'POST', lambda: self.sc.create_group_blog_post_comment(schoolopy.BlogPostComment({'comment': 'C'}), 2, 1)),
            ('create_district_discussion', 'POST', lambda: self.sc.create_district_discussion(schoolopy.Discussion({'id': 2, 'title': 'D'}), 1)),
            ('create_school_discussion', 'POST', lambda: self.sc.create_school_discussion(schoolopy.Discussion({'id': 2, 'title': 'D'}), 1)),
            ('create_section_discussion', 'POST', lambda: self.sc.create_section_discussion(schoolopy.Discussion({'id': 2, 'title': 'D'}), 1)),
            ('create_group_discussion', 'POST', lambda: self.sc.create_group_discussion(schoolopy.Discussion({'id': 2, 'title': 'D'}), 1)),
            ('create_user_update', 'POST', lambda: self.sc.create_user_update(schoolopy.Update({'body': 'U'}), 1)),
            ('create_section_update', 'POST', lambda: self.sc.create_section_update(schoolopy.Update({'body': 'U'}), 1)),
            ('create_group_update', 'POST', lambda: self.sc.create_group_update(schoolopy.Update({'body': 'U'}), 1)),
            ('update_user_update', 'PUT', lambda: self.sc.update_user_update(schoolopy.Update({'body': 'U'}), 1)),
            ('update_section_update', 'PUT', lambda: self.sc.update_section_update(schoolopy.Update({'body': 'U'}), 1)),
            ('update_group_update', 'PUT', lambda: self.sc.update_group_update(schoolopy.Update({'body': 'U'}), 1)),
            ('create_user_update_comment', 'POST', lambda: self.sc.create_user_update_comment(schoolopy.UpdateComment({'comment': 'C'}), 2, 1)),
            ('create_section_update_comment', 'POST', lambda: self.sc.create_section_update_comment(schoolopy.UpdateComment({'comment': 'C'}), 2, 1)),
            ('create_group_update_comment', 'POST', lambda: self.sc.create_group_update_comment(schoolopy.UpdateComment({'comment': 'C'}), 2, 1)),
            ('create_section_media_album', 'POST', lambda: self.sc.create_section_media_album(schoolopy.MediaAlbum({'title': 'A'}), 1)),
            ('create_group_media_album', 'POST', lambda: self.sc.create_group_media_album(schoolopy.MediaAlbum({'title': 'A'}), 1)),
            ('update_section_media_album_content', 'PUT', lambda: self.sc.update_section_media_album_content(schoolopy.Media({'caption': 'M'}), 3, 2, 1)),
            ('update_group_media_album_content', 'PUT', lambda: self.sc.update_group_media_album_content(schoolopy.Media({'caption': 'M'}), 3, 2, 1)),
            ('create_section_media_album_content', 'POST', lambda: self.sc.create_section_media_album_content(schoolopy.Media({'caption': 'M'}), 3, 2, 1)),
            ('create_group_media_album_content', 'POST', lambda: self.sc.create_group_media_album_content(schoolopy.Media({'caption': 'M'}), 3, 2, 1)),
            ('create_school_media_album', 'POST', lambda: self.sc.create_school_media_album(schoolopy.Document({'title': 'Doc'}), 1)),
            ('update_school_document', 'PUT', lambda: self.sc.update_school_document(schoolopy.Document({'title': 'Doc'}), 2, 1)),
            ('update_section_document', 'PUT', lambda: self.sc.update_section_document(schoolopy.Document({'title': 'Doc'}), 2, 1)),
            ('create_assignment', 'POST', lambda: self.sc.create_assignment(schoolopy.Assignment({'title': 'HW'}), 1)),
        ]

        for name, expected_method, call_fn in cases:
            with self.subTest(method=name):
                _, req = self._capture_request({'id': 1}, call_fn)
                self.assertEqual(req['method'], expected_method)
                self.assertIsInstance(req['parsed_json'], dict)

    def test_bulk_post_and_put_siblings(self):
        cases = [
            (
                'create_users',
                'POST',
                [{'id': 1}],
                lambda: self.sc.create_users([schoolopy.User({'name_first': 'A'})]),
                {'users': {'user': [{'name_first': 'A'}]}},
            ),
            (
                'update_users',
                'PUT',
                [{'id': 1}],
                lambda: self.sc.update_users([schoolopy.User({'name_first': 'A'})]),
                {'users': {'user': [{'name_first': 'A'}]}},
            ),
            (
                'create_section_enrollments',
                'POST',
                [{'id': 1}],
                lambda: self.sc.create_section_enrollments([schoolopy.Enrollment({'uid': 1})], 10),
                {'enrollments': {'enrollment': [{'uid': 1}]}},
            ),
            (
                'create_group_enrollments',
                'POST',
                [{'id': 1}],
                lambda: self.sc.create_group_enrollments([schoolopy.Enrollment({'uid': 1})], 10),
                {'enrollments': {'enrollment': [{'uid': 1}]}},
            ),
            (
                'update_section_enrollments',
                'PUT',
                [{'id': 1}],
                lambda: self.sc.update_section_enrollments([schoolopy.Enrollment({'uid': 1})], 10),
                {'enrollments': {'enrollment': [{'uid': 1}]}},
            ),
            (
                'update_group_enrollments',
                'PUT',
                [{'id': 1}],
                lambda: self.sc.update_group_enrollments([schoolopy.Enrollment({'uid': 1})], 10),
                {'enrollments': {'enrollment': [{'uid': 1}]}},
            ),
            (
                'create_grading_categories',
                'PUT',
                {'grading_category': [{'id': 1}]},
                lambda: self.sc.create_grading_categories([schoolopy.GradingCategory({'title': 'Tests'})], 10),
                {'grading_categories': {'grading_category': [{'title': 'Tests'}]}},
            ),
            (
                'create_grading_groups',
                'PUT',
                {'grading_group': [{'id': 1}]},
                lambda: self.sc.create_grading_groups([schoolopy.GradingGroup({'title': 'G1'})], 10),
                {'grading_groups': {'grading_group': [{'title': 'G1'}]}},
            ),
        ]

        for name, expected_method, response_payload, call_fn, expected_json in cases:
            with self.subTest(method=name):
                _, req = self._capture_request(response_payload, call_fn)
                self.assertEqual(req['method'], expected_method)
                self.assertEqual(req['parsed_json'], expected_json)

    def test_already_direct_model_post_and_put_methods(self):
        _, req_create = self._capture_request(
            {'id': 1},
            lambda: self.sc.create_user(schoolopy.User({'name_first': 'A'})),
        )
        self.assertEqual(req_create['method'], 'POST')
        self.assertEqual(req_create['parsed_json'], {'name_first': 'A'})

        _, req_update = self._capture_request(
            {'id': 1},
            lambda: self.sc.update_user(schoolopy.User({'name_first': 'B'}), 1),
        )
        self.assertEqual(req_update['method'], 'PUT')
        self.assertEqual(req_update['parsed_json'], {'name_first': 'B'})

        _, req_reply = self._capture_request(
            {'id': 1},
            lambda: self.sc.create_district_discussion_reply(
                schoolopy.DiscussionReply({'comment': 'Hi'}), 2, 1
            ),
        )
        self.assertEqual(req_reply['method'], 'POST')
        self.assertEqual(req_reply['parsed_json'], {'comment': 'Hi'})


if __name__ == '__main__':
    unittest.main()
