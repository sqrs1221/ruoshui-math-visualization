import unittest
from engine.join_preview import verify_global_records, verify_join_score


class JoinProvenanceTests(unittest.TestCase):
    def test_refuse_a_different_source_soundtrack(self):
        verify_join_score(None,'legacy')
        verify_join_score({'score_sha256':'original'},'original')
        with self.assertRaisesRegex(ValueError,'recorded render score'):
            verify_join_score({'score_sha256':'original'},'different')

    def test_validate_each_global_identity_not_just_length(self):
        verify_global_records({},525,2)
        verify_global_records({'frame_records':[{'frame':525},{'frame':526}]},525,2)
        for ids in ([524,525],[525,525],[525,527],[525]):
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError,'global frame IDs'):
                verify_global_records({'frame_records':[{'frame':i} for i in ids]},525,2)
