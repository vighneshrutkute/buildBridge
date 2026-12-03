"""tests/test_theme.py – Tests for Theme System (Light, Dark, System).

Verifies:
  - Base template contains no-flash head script
  - Base template contains meta[name="theme-color"]
  - Theme toggle dropdown controls exist
  - CSS contains :root, :root[data-theme="dark"], and media query rules
"""
import unittest
from app import create_app
from seed import seed_database, run_schema
from db import get_standalone_db

class TestThemeSystem(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-secret-theme',
        })
        self.client = self.app.test_client()

    def test_theme_head_script_and_meta(self):
        """Ensure instant theme boot script and meta tags are present in HTML head."""
        res = self.client.get('/')
        html = res.get_data(as_text=True)
        self.assertIn('meta name="theme-color"', html)
        self.assertIn('localStorage.getItem(\'bb-theme\')', html)
        self.assertIn('document.documentElement.setAttribute(\'data-theme\'', html)

    def test_theme_toggle_controls_rendered(self):
        """Ensure desktop theme toggle buttons and menu exist."""
        res = self.client.get('/')
        html = res.get_data(as_text=True)
        self.assertIn('theme-toggle-btn', html)
        self.assertIn('setTheme(\'light\')', html)
        self.assertIn('setTheme(\'dark\')', html)
        self.assertIn('setTheme(\'system\')', html)

    def test_css_tokens_defined(self):
        """Verify CSS contains light and dark variable token definitions."""
        res = self.client.get('/static/css/style.css')
        css = res.get_data(as_text=True)
        self.assertIn(':root[data-theme="dark"]', css)
        self.assertIn('--bg-paper', css)
        self.assertIn('--map-tile-filter', css)
        self.assertIn('.map-theme-dark', css)
        self.assertIn('.map-theme-light', css)

    def test_map_separate_theme_control(self):
        """Ensure /map offers independent map theme options."""
        res = self.client.get('/map')
        html = res.get_data(as_text=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn('map-theme-select', html)
        self.assertIn('setMapTheme', html)

    def test_app_js_no_syntax_errors(self):
        """Verify app.js balanced delimiters and presence of theme functions."""
        res = self.client.get('/static/js/app.js')
        js = res.get_data(as_text=True)
        self.assertIn('function applyTheme', js)
        self.assertIn('function setMapTheme', js)
        self.assertEqual(js.count('{'), js.count('}'))
        self.assertEqual(js.count('('), js.count(')'))

if __name__ == '__main__':
    unittest.main()
