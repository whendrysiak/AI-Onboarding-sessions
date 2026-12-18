from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

from flask import Flask, render_template, request


def create_app(test_config=None):
    app = Flask(__name__)

    if test_config:
        app.config.update(test_config)

    @app.route("/", methods=["GET", "POST"])
    def index():
        city = ""
        weather = None
        error = None

        if request.method == "POST":
            city = request.form.get("city", "").strip()

            if not city:
                error = "Please enter a city name."
            else:
                try:
                    weather = get_weather(city)
                except LookupError as exc:
                    error = str(exc)
                except HTTPError as exc:
                    if exc.code == 404:
                        error = "City not found. Check the spelling and try again."
                    else:
                        error = "The weather service is temporarily unavailable."
                except URLError:
                    error = "The weather service could not be reached. Please try again."

        return render_template("index.html", city=city, weather=weather, error=error)

    return app


def get_weather(city):
    url = f"https://wttr.in/{quote(city)}?format=j1"

    with urlopen(url, timeout=10) as response:
        import json

        data = json.loads(response.read().decode("utf-8"))

    current = data.get("current_condition", [])
    nearest = data.get("nearest_area", [])
    if not current:
        raise LookupError("City not found. Check the spelling and try again.")

    condition = current[0]
    description = condition.get("weatherDesc", [{}])[0].get("value", "Unknown")
    icon_url = condition.get("weatherIconUrl", [{}])[0].get("value")

    area = nearest[0] if nearest else {}
    area_name = area.get("areaName", [{}])[0].get("value")
    country = area.get("country", [{}])[0].get("value")
    resolved_city = area_name or city
    if country:
        resolved_city = f"{resolved_city}, {country}"

    return {
        "city": resolved_city,
        "description": description,
        "temperature": condition.get("temp_C"),
        "feels_like": condition.get("FeelsLikeC"),
        "humidity": condition.get("humidity"),
        "wind": condition.get("windspeedKmph"),
        "icon": icon_url,
    }


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
