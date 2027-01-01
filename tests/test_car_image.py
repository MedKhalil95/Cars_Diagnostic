import unittest
from unittest.mock import Mock, patch

from car_image import fetch_car_image_url
from app import app


def api_response(payload):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = payload
    return response


class CarImageSearchTests(unittest.TestCase):
    @patch("car_image.SESSION.get")
    def test_retries_without_year_and_resolves_thumbnail(self, get):
        image_url = "https://upload.wikimedia.org/example/car.jpg"
        get.side_effect = [
            api_response({"query": {"search": []}}),
            api_response({
                "query": {"search": [{"title": "File:BYD F0.jpg"}]}
            }),
            api_response({
                "query": {"pages": {
                    "1": {"imageinfo": [{"thumburl": image_url}]}
                }}
            }),
        ]

        self.assertEqual(fetch_car_image_url("BYD\n", "F0", 2020), image_url)
        self.assertEqual(get.call_args_list[0].kwargs["params"]["srsearch"], "2020 BYD F0")
        self.assertEqual(get.call_args_list[1].kwargs["params"]["srsearch"], "BYD F0")

    @patch("car_image._search_wikipedia", return_value="https://upload.wikimedia.org/car.jpg")
    @patch("car_image._search_commons", return_value=None)
    def test_falls_back_to_wikipedia_after_commons_misses(self, search_commons, search_wikipedia):
        image_url = fetch_car_image_url("Geely", "Emgrand", 2020)

        self.assertEqual(image_url, "https://upload.wikimedia.org/car.jpg")
        search_wikipedia.assert_called_once_with("Geely", "Emgrand")
        self.assertEqual(search_commons.call_count, 2)

    @patch("car_image.fetch_car_image_url", side_effect=[None, "https://upload.wikimedia.org/car.jpg"])
    def test_not_found_is_not_cached_and_whitespace_is_normalized(self, fetch_image):
        client = app.test_client()
        path = "/api/car-image?brand=TestBrand%0A&model=TestModel&year=2020"

        first = client.get(path)
        second = client.get(path)
        third = client.get(path)

        self.assertFalse(first.json["found"])
        self.assertTrue(second.json["found"])
        self.assertTrue(third.json["found"])
        self.assertEqual(fetch_image.call_count, 2)
        fetch_image.assert_called_with("TestBrand", "TestModel", 2020)


if __name__ == "__main__":
    unittest.main()
