"""Human-readable metadata for the P09 request-response LTL claims."""

PROPERTIES = {
    "p_mutex": {
        "kind": "Safety",
        "description": "метки запроса и подтверждения не истинны одновременно",
        "formula": "G(!(req && ack))",
        "expected": "true",
    },
    "p_no_error": {
        "kind": "Safety",
        "description": "состояние ошибки недостижимо из начального состояния",
        "formula": "G(!error)",
        "expected": "true",
    },
    "p_ack_after_request": {
        "kind": "Safety",
        "description": "подтверждение достигается только после запроса",
        "formula": "G(ack -> req_seen)",
        "expected": "true",
    },
    "p_request_response": {
        "kind": "Liveness / response",
        "description": "каждый запрос на любом пути когда-нибудь получает ответ",
        "formula": "G(req -> F(ack))",
        "expected": "false",
    },
    "p_eventual_ack": {
        "kind": "Liveness",
        "description": "на любом пути когда-нибудь наступает подтверждение",
        "formula": "F(ack)",
        "expected": "false",
    },
}
