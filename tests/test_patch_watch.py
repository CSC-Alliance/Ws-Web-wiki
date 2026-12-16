import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from watch import compare_paragraphs, paragraph_hashes, record_paragraphs


class PatchWatchTests(unittest.TestCase):
    def test_localize_content_independently_of_html_shell(self):
        old=paragraph_hashes('<p>Intro</p><li>Damage 25%</li><p>End</p><div class="A')
        new=paragraph_hashes('<p><strong>Intro</strong></p><li>Damage 15%</li><script>ignore me</script><p>End</p><div class="B')
        self.assertEqual(compare_paragraphs(old,new),[dict(kind='replace',previous=[1,2],current=[1,2])])
        self.assertEqual(compare_paragraphs(old,paragraph_hashes(
            '<p>Intro</p><li> Damage 25% </li><p>End</p><div class="C')),[])

    def test_missing_approved_body_then_comparison_on_next_observation(self):
        version='45-0-0'
        old={version:dict(sha256='a'*64)}
        first={version:dict(sha256='b'*64)}
        second={version:dict(sha256='c'*64)}
        with TemporaryDirectory() as folder, patch('watch.WATCH',Path(folder)):
            report=Path(folder)/'patch-paragraph-report.json'
            first_body=paragraph_hashes('<p>Same</p><p>Same</p><li>First</li>')
            next_body=paragraph_hashes('<p>Same</p><p>Same</p><li>Next</li>')
            record_paragraphs(old,first,first,{version:first_body})
            first_state=json.loads(report.read_text('utf8'))[version]
            self.assertEqual(first_state['baseline'],'unavailable')
            self.assertNotIn('changes',first_state)

            record_paragraphs(old,first,second,{version:next_body})
            delta=json.loads(report.read_text('utf8'))[version]
            self.assertEqual(delta['baseline'],'prior observation')
            self.assertEqual(delta['approvedSha256'],'a'*64)
            self.assertEqual(delta['changes'],[dict(kind='replace',previous=[2,3],current=[2,3])])

            record_paragraphs(first,second,second,{version:next_body})
            self.assertEqual(json.loads(report.read_text('utf8'))[version]['baseline'],'approved')
