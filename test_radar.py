import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import updater as u
from terminal import progress

class Tests(unittest.TestCase):
    def test_progress(self):
        for done,percent,left in [('0',0,'1.2'),('0.30',25,'0.9'),('1.2',100,'0')]:
            p,total,filled,remaining=progress(dict(origQty='1.20',executedQty=done))
            self.assertEqual((p,total,remaining),(percent,'1.2',left))
        self.assertIsNone(progress(dict(origQty='0',executedQty='3'))[0])

    def test_update(self):
        name='CODEGA-RADAR-BOT-2.10.0.exe'
        key=Ed25519PrivateKey.generate()
        data=b'test'
        sig=key.sign(u.payload(name,data))
        info=b'{"tag_name":"v2.10.0"}'
        with TemporaryDirectory() as temp, patch.object(u,'PUBLIC',key.public_key().public_bytes_raw().hex()):
            directory=Path(temp)
            with patch.object(u,'fetch',side_effect=[info,sig,data+b'!']):
                with self.assertRaises(InvalidSignature):
                    u.check(directory,'2.9.0')
                self.assertFalse(list(directory.iterdir()))
            with patch.object(u,'fetch',side_effect=[info,sig,data]):
                path,_=u.check(directory,'2.9.0')
                self.assertEqual(path.read_bytes(),data)
                path.write_bytes(b'changed')
                with self.assertRaises(InvalidSignature):
                    u.launch((path,sig),'unused')
            for tag in [info,b'{"tag_name":"v3.0.0","prerelease":true}',b'{"tag_name":"v1.1.0"}']:
                with patch.object(u,'fetch',side_effect=[tag]):
                    self.assertIsNone(u.check(directory,'2.10.0'))
            with self.assertRaises(InvalidSignature):
                u.verify('another.exe',data,sig)

if __name__=='__main__':
    unittest.main()
