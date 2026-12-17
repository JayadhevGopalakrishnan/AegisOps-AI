import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app

class DemoSecurityTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'RENDER':'false', 'AEGISOPS_REQUIRE_AUTH':'1', 'AEGISOPS_DEMO_USER':'judge', 'AEGISOPS_DEMO_PASSWORD':'test-only-password-not-a-secret', 'AEGISOPS_REQUESTS_PER_MINUTE':'2'})
        self.env.start()
        self.addCleanup(self.env.stop)
        app.middleware_stack = None
        self.client = TestClient(app)
        self.auth = ('judge','test-only-password-not-a-secret')
    def test_health_public(self):
        self.assertEqual(self.client.get('/health').json(), {'status':'ok'})
    def test_home_protected(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code,401)
        self.assertIn('Basic',r.headers['www-authenticate'])
        self.assertEqual(self.client.get('/',auth=self.auth).status_code,200)
    def test_all_api_protected(self):
        for path in ('setup','analyze','learn'):
            self.assertEqual(self.client.post('/api/'+path,json={}).status_code,401)
    def test_wrong_password(self):
        self.assertEqual(self.client.get('/',auth=('judge','wrong')).status_code,401)
    def test_missing_config_fails_closed(self):
        os.environ['AEGISOPS_DEMO_PASSWORD']=''
        self.assertEqual(self.client.get('/').status_code,503)
    def test_render_fails_closed(self):
        os.environ.update(RENDER='true',AEGISOPS_REQUIRE_AUTH='0',AEGISOPS_DEMO_USER='',AEGISOPS_DEMO_PASSWORD='')
        self.assertEqual(self.client.get('/').status_code,503)
    def test_cross_site(self):
        self.assertEqual(self.client.post('/api/analyze',json={},auth=self.auth,headers={'Sec-Fetch-Site':'cross-site'}).status_code,403)
    def test_json_required(self):
        self.assertEqual(self.client.post('/api/analyze',data='x',auth=self.auth).status_code,415)
    def test_rate_limit(self):
        for _ in range(2):
            self.assertEqual(self.client.post('/api/analyze',json={},auth=self.auth).status_code,422)
        self.assertEqual(self.client.post('/api/analyze',json={},auth=self.auth).status_code,429)
    def test_local_mode(self):
        os.environ.update(AEGISOPS_REQUIRE_AUTH='0',AEGISOPS_DEMO_USER='',AEGISOPS_DEMO_PASSWORD='')
        self.assertEqual(self.client.get('/').status_code,200)
    def test_authorized_api_dispatch(self):
        with patch('app.get_agent') as agent:
            agent.return_value.analyze.return_value = {'analysis':'mock'}
            r=self.client.post('/api/analyze',json={'incident':'test incident for API'},auth=self.auth)
            self.assertEqual(r.json(),{'analysis':'mock'})
            agent.return_value.analyze.assert_called_once_with('test incident for API',True)
    def test_no_store(self):
        self.assertEqual(self.client.get('/',auth=self.auth).headers['cache-control'],'no-store')

if __name__=='__main__': unittest.main()
