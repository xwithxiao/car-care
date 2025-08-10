window.onload = function () {
    {% if user.role == "mechanic" %}
        initMap({{ latitude|default:23.8103 }}, {{ longitude|default:90.4125 }});
    {% endif %}
};
