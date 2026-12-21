DO $migration$
DECLARE
  target record;
  column_info record;
  view_definition text;
BEGIN
  FOR target IN
    SELECT * FROM (VALUES
      ('meetings', 'meetingscomplete', ARRAY['redactiondate', 'meetingdate']),
      ('decisions', 'decisionscomplete', ARRAY['initialdate', 'duedate', 'completeddate'])
    ) AS targets(table_name, view_name, timestamp_columns)
  LOOP
    IF to_regclass(format('%I.%I', current_schema(), target.table_name)) IS NULL THEN
      RAISE EXCEPTION 'Missing table %.%', current_schema(), target.table_name;
    END IF;

    view_definition := NULL;
    IF (
      SELECT count(*) FROM information_schema.columns c
      WHERE c.table_schema = current_schema()
        AND c.table_name = target.table_name
        AND c.column_name = ANY(target.timestamp_columns)
        AND c.data_type IN ('date', 'timestamp with time zone')
    ) <> cardinality(target.timestamp_columns) THEN
      RAISE EXCEPTION 'Missing or unsupported date column in %.%', current_schema(), target.table_name;
    END IF;

    FOR column_info IN
      SELECT c.column_name, c.data_type FROM information_schema.columns c
      WHERE c.table_schema = current_schema()
        AND c.table_name = target.table_name
        AND c.column_name = ANY(target.timestamp_columns)
        AND c.data_type = 'date'
    LOOP
      IF view_definition IS NULL THEN
        view_definition := pg_get_viewdef(to_regclass(format('%I.%I', current_schema(), target.view_name)));
        IF view_definition IS NULL THEN
          RAISE EXCEPTION 'Missing view %.%', current_schema(), target.view_name;
        END IF;
        EXECUTE format('DROP VIEW %I', target.view_name);
      END IF;

      EXECUTE format(
        'ALTER TABLE %I ALTER COLUMN %I TYPE TIMESTAMPTZ USING %I::timestamp AT TIME ZONE %L',
        target.table_name, column_info.column_name, column_info.column_name, 'America/Montreal'
      );
    END LOOP;

    IF view_definition IS NOT NULL THEN
      EXECUTE format('CREATE VIEW %I AS %s', target.view_name, view_definition);
    END IF;

    IF target.table_name = 'decisions' THEN
      UPDATE public.notificationsTarget AS notification
      SET eventAt = decision.dueDate
      FROM decisions AS decision
      WHERE notification.orgId::text = current_schema()
        AND notification.targetId = decision.id
        AND notification.type = 'DecisionDue'
        AND decision.dueDate IS NOT NULL
        AND notification.eventAt IS DISTINCT FROM decision.dueDate;
    END IF;
  END LOOP;
END
$migration$;
