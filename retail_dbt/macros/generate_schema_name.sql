-- macros/generate_schema_name.sql
--
-- Routing logic:
--   models in models/staging/   → silver schema
--   models in models/marts/     → gold schema
--   everything else              → default schema from profiles.yml
--
-- How it works:
--   dbt passes the node's configured schema (custom_schema_name) and the
--   target's default schema (default_schema_name) into this macro.
--   We override it entirely based on the model's file path instead, so
--   developers never have to set schema: in every model config block.

{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- set node_path = node.fqn | join('/') -%}
    {%- if 'staging' in node_path -%}
        silver
    {%- elif 'marts' in node_path -%}
        gold

    {%- elif custom_schema_name is not none -%}
        {{ custom_schema_name | trim }}
    {%- else -%}
        {{ default_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}