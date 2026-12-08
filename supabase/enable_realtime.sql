-- Optional: Run in Supabase Dashboard -> SQL Editor to enable Postgres Realtime broadcasts
-- on core live HR Connect tables after the Flask app initializes the schema.

alter publication supabase_realtime add table notifications;
alter publication supabase_realtime add table leave_requests;
alter publication supabase_realtime add table attendance_records;
alter publication supabase_realtime add table announcements;
alter publication supabase_realtime add table applications;
