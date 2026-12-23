import unittest
from unittest.mock import Mock

from worker import calculate, handle


class MetricsTest(unittest.TestCase):
    def test_metrics(self):
        self.assertEqual(calculate("mean", [30, 45, 60]), 45)
        self.assertEqual(calculate("peak", [48, 71, 33]), 71)
        self.assertEqual(calculate("ratio", [36, 80]), 45)

    def test_ack(self):
        channel = Mock()
        handle(
            channel,
            Mock(routing_key="peak", delivery_tag=7),
            None,
            b'{"id":2,"values":[1,2]}',
        )
        channel.basic_ack.assert_called_once_with(7)
        channel.basic_reject.assert_not_called()

    def test_reject(self):
        for body in [
            b'{"id":4,"values":[42,0]}',
            b"bad",
            b"{}",
            b'{"id":5,"values":[]}',
        ]:
            with self.subTest(body=body):
                channel = Mock()
                handle(channel, Mock(routing_key="ratio", delivery_tag=8), None, body)
                channel.basic_reject.assert_called_once_with(8, requeue=False)
                channel.basic_ack.assert_not_called()
