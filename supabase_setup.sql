-- Paste this into your Supabase SQL Editor

-- 1. Create Users Table
CREATE TABLE public.users (
    id UUID DEFAULT auth.uid() PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT,
    password TEXT NOT NULL
);

-- 2. Create Reports Table
CREATE TABLE public.reports (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    user_id UUID REFERENCES public.users(id) ON DELETE CASCADE,
    type TEXT CHECK (type IN ('complaint', 'crime', 'missing')),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    location TEXT NOT NULL,
    pincode TEXT NOT NULL,
    date TIMESTAMP DEFAULT now(),
    status TEXT DEFAULT 'Pending' CHECK (status IN ('Pending', 'Investigating', 'Resolved'))
);

-- 3. Enable RLS (Optional best practice, but we do server-side auth here via python)
-- Since we are doing server-side python execution with ANON KEY acting effectively with permissions or service roles,
-- ensure the RLS policies either allow all (if using service_role) or match the schema.
-- For this simple prototype relying purely on Python backend logic, we drop RLS for standard interaction if needed,
-- but by default, Supabase creates tables without RLS enabled unless explicitly turned on.
