-- SmartQGen v2 migration: structured papers + exam metadata + question sub-parts
-- Run via: python migrate_db.py

-- QuestionBank extensions
ALTER TABLE QuestionBank ADD COLUMN part_group INTEGER DEFAULT 1;
ALTER TABLE QuestionBank ADD COLUMN sub_part TEXT DEFAULT 'a';
ALTER TABLE QuestionBank ADD COLUMN rbt_level TEXT DEFAULT 'L2';

-- ExamPaper metadata (user-specified header fields)
ALTER TABLE ExamPaper ADD COLUMN course_code TEXT;
ALTER TABLE ExamPaper ADD COLUMN course_name TEXT;
ALTER TABLE ExamPaper ADD COLUMN exam_time TEXT;
ALTER TABLE ExamPaper ADD COLUMN semester_label TEXT;

-- PaperQuestions layout metadata
ALTER TABLE PaperQuestions ADD COLUMN part_label TEXT;
ALTER TABLE PaperQuestions ADD COLUMN part_group INTEGER DEFAULT 1;
ALTER TABLE PaperQuestions ADD COLUMN sub_part TEXT;
ALTER TABLE PaperQuestions ADD COLUMN main_question_num INTEGER;
