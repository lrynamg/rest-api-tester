import validators


def test_blank_method_means_get():
    assert validators.validate_method("") == ("GET", None)


def test_method_is_uppercased():
    assert validators.validate_method("post") == ("POST", None)


def test_unknown_method_rejected():
    method, error = validators.validate_method("FETCH")
    assert method is None
    assert "not a supported method" in error


def test_url_without_scheme_gets_https():
    assert validators.validate_url("example.com/api") == ("https://example.com/api", None)


def test_empty_url_rejected():
    assert validators.validate_url("   ")[1] == "The URL cannot be empty."


def test_ftp_url_rejected():
    assert "http" in validators.validate_url("ftp://example.com")[1]


def test_url_with_space_rejected():
    assert validators.validate_url("https://exa mple.com")[0] is None


def test_header_parsed():
    assert validators.parse_header("Accept: application/json") == (("Accept", "application/json"), None)


def test_header_without_colon_rejected():
    assert validators.parse_header("Accept")[0] is None


def test_json_body_parsed():
    assert validators.parse_json_body('{"a": 1}') == ({"a": 1}, None)


def test_empty_body_is_allowed():
    assert validators.parse_json_body("") == (None, None)


def test_bad_json_body_rejected():
    body, error = validators.parse_json_body("{oops")
    assert body is None
    assert "not valid JSON" in error


def test_expected_status_parsed():
    assert validators.parse_expected_status("404") == (404, None)
    assert validators.parse_expected_status("") == (None, None)


def test_expected_status_out_of_range_rejected():
    assert validators.parse_expected_status("999")[0] is None
    assert validators.parse_expected_status("abc")[0] is None
