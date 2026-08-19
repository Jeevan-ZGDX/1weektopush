from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
import random
import re

from myapp.models import (
    School, User, StudentClass, Exam, Question, Choice,
    ExamAttempt, StudentAnswer, ExamQuestion
)

fake = Faker()
Faker.seed(42)


def generate_username(role_prefix, identifier):
    raw = f"{role_prefix}_{identifier}"
    username = re.sub(r'[^a-z0-9_]', '', raw.lower())
    return username


class Command(BaseCommand):
    help = 'Seed the database with dummy data for CognIQ'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Skip confirmation prompt',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Starting to seed data...')

        # 1. Create School
        self.stdout.write('Creating school...')
        school, created = School.objects.get_or_create(
            name='Global Institute of Technology',
            defaults={
                'slug': 'global-institute-of-technology',
                'address': '123 Education Street, Tech City',
                'phone': '+1-555-0101',
                'email': 'info@git.edu',
                'is_active': True,
            }
        )
        if created:
            self.stdout.write(f'  Created school: {school.name}')
        else:
            self.stdout.write(f'  School already exists: {school.name}')

        # 2. Create Users (Admin, Teachers, Students)
        self.stdout.write('Creating users...')

        # Create admin user
        admin, created = User.objects.get_or_create(
            username='admin_super',
            defaults={
                'email': 'admin@git.edu',
                'first_name': 'Super',
                'last_name': 'Administrator',
                'role': 'admin',
                'school': school,
                'is_staff': True,
                'is_superuser': True,
                'is_active': True,
            }
        )
        if created:
            admin.set_password('admin123')
            admin.save()
            self.stdout.write(f'  Created admin: {admin.username}')

        # Create teachers
        teacher_names = [
            ('Dr. Alice', 'Williams'),
            ('Prof. Bob', 'Johnson'),
            ('Dr. Carol', 'Brown'),
            ('Prof. David', 'Davis'),
            ('Dr. Eve', 'Miller'),
        ]

        teachers = []
        for i, (first, last) in enumerate(teacher_names):
            username = generate_username('tch', f'{i+1:03d}')
            # Ensure uniqueness
            while User.objects.filter(username=username).exists():
                username = f"tch_{i+1}_{random.randint(100,999)}"

            teacher_email = f"teacher{i+1}@git.edu"
            while User.objects.filter(email=teacher_email).exists():
                teacher_email = f"teacher{i+1}_{random.randint(100,999)}@git.edu"

            teacher = User.objects.create_user(
                username=username,
                email=teacher_email,
                first_name=first,
                last_name=last,
                role='teacher',
                school=school,
                phone_number=fake.phone_number(),
                is_staff=True,
                is_active=True,
            )
            teachers.append(teacher)
            self.stdout.write(f'  Created teacher: {teacher.username} ({teacher.first_name} {teacher.last_name})')

        # Create students
        student_bases = []
        for i in range(50):
            # Generate identifiers like '10A-042', '11B-015', etc.
            year = random.choice(['2024', '2023', '2022', '2021'])
            section = random.choice(['A', 'B', 'C', 'D'])
            roll = random.randint(1, 50)
            identifier = f'{year}{section}-{roll:03d}'

            username = generate_username('stu', identifier)
            while User.objects.filter(username=username).exists():
                identifier = f'{year}{section}-{random.randint(1, 50):03d}'
                username = generate_username('stu', identifier)

            student_email = f"student{i+1}@git.edu"
            while User.objects.filter(email=student_email).exists():
                student_email = f"student{i+1}_{random.randint(100,999)}@git.edu"

            student = User.objects.create_user(
                username=username,
                email=student_email,
                first_name=fake.first_name(),
                last_name=fake.last_name(),
                role='student',
                school=school,
                batch=f'{year}-{int(year)+4}',
                phone_number=fake.phone_number(),
                is_active=True,
            )
            student_bases.append(student)

            if (i + 1) % 10 == 0:
                self.stdout.write(f'  Created {i+1}/50 students...')

        self.stdout.write(f'  Created {len(student_bases)} students')

        # 3. Create StudentClasses
        self.stdout.write('Creating classes...')

        department_choices = [
            'Artificial Intelligence & Data Science',
            'Computer Science Engineering',
            'CSE (AI and Machine Learning)',
            'Electronics & Communication Engineering',
            'EE (VLSI Design & Technology)',
            'Electrical & Electronics Engineering',
            'Mechanical Engineering',
            'Sciences & Humanities',
            'Computer Science & Business Systems',
            'CSE (Cyber Security)',
            'Information Technology',
            'ECE (Advanced Comm. Technology)',
            'Biomedical Engineering',
            'B.E Mechatronics Engineering',
            'Civil Engineering',
        ]

        # Distribute students across classes
        students_per_class = 30
        classes_created = []

        for dept in department_choices[:8]:  # Create 8 departments
            class_name = f'{dept[:10]} - Section {random.choice(["A", "B"])}'
            batch = random.choice(['2024-2028', '2023-2027', '2022-2026'])

            student_class, created = StudentClass.objects.get_or_create(
                name=class_name,
                batch=batch,
                department=dept,
                school=school,
                created_by=random.choice(teachers),
                defaults={
                    'description': f'{dept} class section {random.choice(["A", "B"])}',
                    'allow_self_enrollment': random.choice([True, False]),
                }
            )

            if created:
                # Add students to this class (up to capacity)
                class_students = random.sample(student_bases, min(students_per_class, len(student_bases)))
                student_class.students.add(*class_students)
                classes_created.append(student_class)
                self.stdout.write(f'  Created class: {student_class.name} ({student_class.student_count} students)')

            # Remove assigned students from pool
            for s in class_students:
                student_bases.remove(s)

            if not student_bases:
                break

        # Create remaining classes with remaining students
        class_count = 0
        while student_bases and class_count < 4:
            dept = random.choice(department_choices)
            class_name = f'{dept[:10]} - Section {random.choice(["A", "B"])}'
            batch = random.choice(['2024-2028', '2023-2027'])

            student_class, created = StudentClass.objects.get_or_create(
                name=class_name,
                batch=batch,
                department=dept,
                school=school,
                created_by=random.choice(teachers),
                defaults={
                    'description': f'{dept} class section {random.choice(["A", "B"])}',
                    'allow_self_enrollment': False,
                }
            )

            if created:
                available = student_bases[:students_per_class]
                student_class.students.add(*available)
                student_bases = student_bases[students_per_class:]
                classes_created.append(student_class)
                class_count += 1
                self.stdout.write(f'  Created class: {student_class.name} ({student_class.student_count} students)')

        # 4. Create Exams
        self.stdout.write('Creating exams...')

        exam_subjects = ['Aptitude', 'GATE']
        exam_types = ['practice_test', 'test']

        # Teachers create exams
        for teacher in teachers[:3]:
            for j in range(random.randint(3, 6)):
                exam_type = random.choice(exam_types)
                subject = random.choice(exam_subjects)

                exam, created = Exam.objects.get_or_create(
                    title=f'{subject} Mock Test {j+1}',
                    subject=subject,
                    exam_type=exam_type,
                    school=school,
                    created_by=teacher,
                    defaults={
                        'description': fake.text()[:200],
                        'department': random.choice(department_choices),
                        'chapter': fake.word() + ' Module',
                        'duration_minutes': random.choice([30, 45, 60, 90]),
                        'pass_percentage': random.choice([40, 50, 60]),
                    }
                )

                if created:
                    # Assign to 2-3 random classes
                    available_classes = random.sample(classes_created, min(3, len(classes_created)))
                    for cls in available_classes:
                        exam.assigned_classes.add(cls)
                        from myapp.models import ExamAssignmentDate
                        ExamAssignmentDate.objects.get_or_create(exam=exam, student_class=cls)

                    # Add questions to exam
                    num_questions = random.randint(5, 15)
                    for q_idx in range(num_questions):
                        question, q_created = Question.objects.get_or_create(
                            school=school,
                            subject=subject,
                            department=exam.department,
                            chapter=exam.chapter,
                            question_text=fake.sentence(nb_words=20),
                            marks=random.choice([1, 2, 3, 4]),
                            explanation=fake.text()[:300],
                            created_by=teacher,
                        )

                        if q_created:
                            # Add 4 choices with 1 correct
                            correct_choice_idx = random.randint(0, 3)
                            for c_idx in range(4):
                                is_correct = (c_idx == correct_choice_idx)
                                Choice.objects.create(
                                    question=question,
                                    choice_text=fake.sentence(nb_words=8),
                                    is_correct=is_correct,
                                    order=c_idx
                                )

                            # Link question to exam
                            ExamQuestion.objects.create(
                                exam=exam,
                                question=question,
                                order=q_idx
                            )

                    self.stdout.write(f'  Created exam: {exam.title} ({exam.exam_type})')

        # 5. Create Exam Attempts
        self.stdout.write('Creating exam attempts...')

        for student in student_bases[:20]:  # 20 students
            # Each student takes 3-5 exams
            student_exams = random.sample(classes_created[:10], min(5, len(classes_created[:10])))

            for cls in student_exams:
                assigned_exams = Exam.objects.filter(assigned_classes=cls)
                if not assigned_exams.exists():
                    continue

                exam = random.choice(list(assigned_exams))
                attempt_mode = 'test' if exam.exam_type == 'test' else random.choice(['test', 'practice'])

                # Check if student already has an attempt
                existing = ExamAttempt.objects.filter(student=student, exam=exam).exists()
                if existing:
                    continue

                attempt = ExamAttempt.objects.create(
                    student=student,
                    exam=exam,
                    student_class=cls,
                    attempt_mode=attempt_mode,
                    total_marks=exam.total_marks,
                )

                # Add some answers
                num_questions = exam.questions.count()
                if num_questions > 0:
                    correct_count = random.randint(1, num_questions)
                    answered_ids = set()

                    for _ in range(random.randint(1, num_questions)):
                        question = random.choice(list(exam.questions.all()))
                        if question.id in answered_ids:
                            continue

                        answered_ids.add(question.id)
                        correct_choice = question.choices.filter(is_correct=True).first()
                        if not correct_choice:
                            continue

                        # Student may or may not pick the correct answer
                        student_choice = random.choice(list(question.choices.all()))
                        is_correct = student_choice.is_correct

                        StudentAnswer.objects.create(
                            attempt=attempt,
                            question=question,
                            selected_choice=student_choice,
                            is_correct=is_correct,
                        )

                    # Calculate score
                    attempt.calculate_score()
                    attempt.save()

                # Also create a practice attempt for practice_test exams
                if exam.exam_type == 'practice_test':
                    practice_attempt = ExamAttempt.objects.create(
                        student=student,
                        exam=exam,
                        student_class=cls,
                        attempt_mode='practice',
                        total_marks=exam.total_marks,
                    )

                    num_questions = exam.questions.count()
                    if num_questions > 0:
                        for _ in range(random.randint(1, num_questions)):
                            question = random.choice(list(exam.questions.all()))
                            if random.random() > 0.5:
                                correct_choice = question.choices.filter(is_correct=True).first()
                                if correct_choice:
                                    StudentAnswer.objects.create(
                                        attempt=practice_attempt,
                                        question=question,
                                        selected_choice=correct_choice,
                                        is_correct=True,
                                    )

        self.stdout.write('')
        self.stdout.write('=== Seeding complete! ===')
        self.stdout.write(f'Created:')
        self.stdout.write(f'  - 1 School')
        self.stdout.write(f'  - 1 Admin user')
        self.stdout.write(f'  - {len(teachers)} Teacher users')
        self.stdout.write(f'  - {len(student_bases)} Student users')
        self.stdout.write(f'  - {len(classes_created)} StudentClasses')
        self.stdout.write(f'  - Exams with questions and choices')
        self.stdout.write(f'  - Exam attempts with answers')