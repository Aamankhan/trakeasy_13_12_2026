import tempfile, unittest, uuid
from pathlib import Path
from unittest.mock import patch
import server
class EnquiryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.patch=patch.object(server,'DB',Path(self.temp.name)/'test.sqlite3');self.patch.start()
        self.data={'requestId':str(uuid.uuid4()),'name':'Test User','email':'test@example.com','phone':'919999999999','message':'Test enquiry','consent':'on'}
    def tearDown(self):
        self.patch.stop();self.temp.cleanup()
    def test_both_accepted_and_duplicate(self):
        with patch.object(server,'deliver_email') as mail,patch.object(server,'deliver_whatsapp') as wa:
            first=server.accept(self.data);second=server.accept(self.data)
            self.assertEqual(first,second);self.assertEqual(first['notifications'],{'email':'accepted','whatsapp':'accepted'})
            self.assertEqual(mail.call_count,1);self.assertEqual(wa.call_count,1)
    def test_failed_notification_keeps_enquiry(self):
        with patch.object(server,'deliver_email',side_effect=RuntimeError),patch.object(server,'deliver_whatsapp'):
            result=server.accept(self.data)
            self.assertTrue(result['accepted']);self.assertEqual(result['notifications']['email'],'not_confirmed')
            with server.db() as c:self.assertEqual(c.execute('SELECT count(*) FROM enquiries').fetchone()[0],1)
    def test_validation(self):
        for change in [{'email':'bad'},{'consent':'no'},{'name':' '},{'phone':'-------'}]:
            with self.assertRaises(ValueError):server.accept({**self.data,**change})
if __name__=='__main__':unittest.main()
