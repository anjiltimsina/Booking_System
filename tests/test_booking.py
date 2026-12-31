from datetime import datetime

import pytest

from app.schemas.analysis import BookingDetails
from app.services.booking import TIMEZONE, IncompleteBookingError, validate_details

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=TIMEZONE)


def make_details(
    name: str | None = "Ram",
    email: str | None = "ram@gmail.com",
    date: str | None = "2027-01-02",
    time: str | None = "15:00",
) -> BookingDetails:
    return BookingDetails(name=name, email=email, date=date, time=time)


def test_complete_details_are_accepted() -> None:
    booking = validate_details(make_details(), NOW)

    assert booking.name == "Ram"
    assert booking.time.hour == 15


def test_missing_and_invalid_fields_are_reported() -> None:
    with pytest.raises(IncompleteBookingError) as error:
        validate_details(make_details(email="ram-at-gmail", time=None), NOW)

    assert error.value.fields == ["email", "time"]


def test_time_earlier_today_is_rejected() -> None:
    with pytest.raises(IncompleteBookingError) as error:
        validate_details(make_details(date="2027-01-01", time="11:59"), NOW)

    assert error.value.fields == ["date", "time"]
