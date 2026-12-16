{% macro log_quality(results) %}
    {% if execute %}
        {% set tests = results | selectattr('node.resource_type', 'equalto', 'test') | list %}
        {% if tests %}
            insert into `{{ target.catalog }}`.frio_monitoring.quality_results
                (invocation_id, test_id, statut, erreurs, logged_at)
            values
            {% for res in tests %}
                ('{{ invocation_id }}', '{{ res.node.unique_id | replace("'", "''") }}',
                 '{{ res.status }}', {{ res.failures if res.failures is number else 'null' }},
                 current_timestamp()){{ ',' if not loop.last }}
            {% endfor %}
        {% endif %}
    {% endif %}
{% endmacro %}
