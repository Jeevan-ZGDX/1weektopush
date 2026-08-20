from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
import random
from datetime import date, timedelta

from myapp.models import School, User, StudentClass, Exam, Question, Choice, ExamAttempt, StudentAnswer, ExamAssignmentDate


def get_unique_email(fake, base_email, existing_emails, suffix=0):
    """Generate a unique email by adding a suffix if needed"""
    if suffix == 0:
        test_email = base_email
    else:
        name_part, domain_part = base_email.split("@")
        test_email = f"{name_part}{suffix}@{domain_part}"
    
    if test_email not in existing_emails:
        existing_emails.add(test_email)
        return test_email
    
    return get_unique_email(fake, base_email, existing_emails, suffix + 1)


class Command(BaseCommand):
    help = "Seed the database with realistic dummy data"

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Skip confirmation prompt",
        )

    def handle(self, *args, **options):
        force = options["force"]

        if not force:
            confirm = input(
                "This will delete existing data and create dummy data. Continue? (y/n): "
            )
            if confirm.lower() != "y":
                self.stdout.write("Aborted.")
                return

        self.stdout.write("Starting to seed database...")
        fake = Faker()
        existing_emails = set()

        with transaction.atomic():
            # ==========================================
            # 1. Create Schools
            # ==========================================
            self.stdout.write("Creating schools...")
            schools = []
            for i in range(2):
                school = School.objects.create(
                    name=fake.company(),
                    address=fake.address(),
                    phone=fake.phone_number(),
                    email=fake.email(),
                    is_active=True,
                )
                schools.append(school)
            self.stdout.write(f"Created {len(schools)} schools")

            # ==========================================
            # 2. Create Users (Admins, Teachers, Students)
            # ==========================================
            self.stdout.write("Creating users...")
            users = []
            roles = ["admin", "teacher", "student"]

            # Track emails per school to ensure uniqueness
            school_emails = {s: set() for s in schools}

            # Create 1 admin per school
            for school in schools:
                while True:
                    base_username = fake.user_name()
                    base_email = fake.email()
                    unique_email = get_unique_email(fake, base_email, school_emails[school])
                    try:
                        admin = User.objects.create_user(
                            username=base_username,
                            first_name=fake.first_name(),
                            last_name=fake.last_name(),
                            role="admin",
                            email=unique_email,
                            password="testpass123",
                            school=school,
                            is_staff=True,
                            is_superuser=True,
                        )
                        school_emails[school].add(unique_email)
                        users.append(admin)
                        break
                    except Exception:
                        continue

            # Create 3 teachers per school
            for school in schools:
                for _ in range(3):
                    while True:
                        base_username = fake.user_name()
                        base_email = fake.email()
                        unique_email = get_unique_email(fake, base_email, school_emails[school])
                        try:
                            teacher = User.objects.create_user(
                                username=base_username,
                                first_name=fake.first_name(),
                                last_name=fake.last_name(),
                                role="teacher",
                                email=unique_email,
                                password="testpass123",
                                school=school,
                            )
                            school_emails[school].add(unique_email)
                            users.append(teacher)
                            break
                        except Exception:
                            continue

            # Create 20 students per school
            for school in schools:
                for _ in range(20):
                    while True:
                        base_username = fake.user_name()
                        base_email = fake.email()
                        unique_email = get_unique_email(fake, base_email, school_emails[school])
                        try:
                            student = User.objects.create_user(
                                username=base_username,
                                first_name=fake.first_name(),
                                last_name=fake.last_name(),
                                role="student",
                                email=unique_email,
                                password="testpass123",
                                school=school,
                            )
                            school_emails[school].add(unique_email)
                            users.append(student)
                            break
                        except Exception:
                            continue

            self.stdout.write(f"Created {len(users)} users")

            # ==========================================
            # 3. Create Student Classes
            # ==========================================
            self.stdout.write("Creating student classes...")
            departments = [
                "Computer Science Engineering",
                "Electronics & Communication Engineering",
                "Mechanical Engineering",
                "Electrical & Electronics Engineering",
                "Civil Engineering",
                "Artificial Intelligence & Data Science",
            ]

            classes_created = []
            for school in schools:
                for dept in departments:
                    # Create 1 section per department
                    class_name = f"{dept} - Section 1"
                    # Get a teacher from this school
                    teacher_for_class = random.choice([
                        u for u in users if u.role == "teacher" and u.school == school
                    ])
                    student_class = StudentClass.objects.create(
                        name=class_name,
                        description=fake.text(max_nb_chars=200),
                        department=dept,
                        school=school,
                        batch=f"2024-2028",
                        allow_self_enrollment=random.choice([True, False]),
                        created_by=teacher_for_class,
                    )
                    # Add 10-15 students to each class
                    class_students = random.sample(
                        [u for u in users if u.role == "student" and u.school == school],
                        k=random.randint(10, 15),
                    )
                    student_class.students.set(class_students)
                    classes_created.append(student_class)

            self.stdout.write(f"Created {len(classes_created)} student classes")

            # ==========================================
            # 4. Create Exams
            # ==========================================
            self.stdout.write("Creating exams...")
            subjects = ["Aptitude", "GATE"]
            exam_types = ["practice_test", "test"]

            departments_list = [
                "Computer Science Engineering",
                "Electronics & Communication Engineering",
                "Mechanical Engineering",
                "Electrical & Electronics Engineering",
                "Civil Engineering",
                "Artificial Intelligence & Data Science",
            ]

            exams_created = []
            for school in schools:
                # Create 5 exams per school
                for i in range(5):
                    created_by = random.choice(
                        [u for u in users if u.role == "teacher" and u.school == school]
                    )
                    exam = Exam.objects.create(
                        title=fake.catch_phrase(),
                        subject=random.choice(subjects),
                        description=fake.text(max_nb_chars=300),
                        exam_type=random.choice(exam_types),
                        duration_minutes=random.randint(30, 180),
                        department=random.choice(departments_list),
                        chapter=fake.word(),
                        is_cloned=random.choice([True, False]),
                        created_by=created_by,
                        school=school,
                        pass_percentage=random.choice([40, 50, 60, 70]),
                    )

                    # Assign to 2-3 random classes
                    school_classes = [
                        c for c in classes_created if c.school == school
                    ]
                    assigned_classes = random.sample(
                        school_classes, k=random.randint(2, min(3, len(school_classes)))
                    )
                    exam.assigned_classes.set(assigned_classes)

                    # Add 3-5 questions to each exam
                    for q_idx in range(random.randint(3, 5)):
                        question = Question.objects.create(
                            school=school,
                            created_by=created_by,
                            subject=exam.subject,
                            department=exam.department,
                            chapter=exam.chapter,
                            question_text=fake.sentence(nb_words=20),
                            marks=random.choice([1, 2, 3, 5]),
                            explanation=fake.text(max_nb_chars=200) if random.random() > 0.3 else None,
                        )

                        # Add 4 choices
                        for j in range(4):
                            Choice.objects.create(
                                question=question,
                                choice_text=fake.word(),
                                is_correct=(j == random.randint(0, 3)),  # Random correct
                                order=j,
                            )

                    exams_created.append(exam)

            self.stdout.write(f"Created {len(exams_created)} exams with questions")

            # ==========================================
            # 5. Create Exam Attempts (Student exam taking)
            # ==========================================
            self.stdout.write("Creating exam attempts...")
            attempt_count = 0

            for school in schools:
                school_students = [u for u in users if u.role == "student" and u.school == school]
                school_exams = [e for e in exams_created if e.school == school]
                school_classes = [c for c in classes_created if c.school == school]

                for student in school_students:
                    # Each student takes 2-4 exams
                    num_exams_to_take = random.randint(2, min(4, len(school_exams)))
                    selected_exams = random.sample(school_exams, k=num_exams_to_take)

                    for exam in selected_exams:
                        # Determine which class this attempt is for
                        student_classes = [
                            sc for sc in school_classes if student in sc.students.all()
                        ]
                        if not student_classes:
                            continue

                        target_class = random.choice(student_classes)

                        # Determine attempt mode based on exam type
                        attempt_mode = exam.exam_type

                        # Create attempt
                        attempt_start = fake.date_time_between(
                            start_date=-timedelta(days=30), end_date="now"
                        )

                        attempt = ExamAttempt.objects.create(
                            student=student,
                            exam=exam,
                            student_class=target_class,
                            attempt_mode=attempt_mode,
                            started_at=attempt_start,
                            is_completed=random.choice([True, False]),
                            has_violation=random.choice([True, False])
                            if attempt_mode == "test"
                            else False,
                            violation_reason=fake.sentence()
                            if random.choice([True, False])
                            else None,
                        )

                        # If completed, add a submitted_at time
                        if attempt.is_completed:
                            attempt.submitted_at = fake.date_time_between(
                                start_date=attempt_start, end_date="now"
                            )
                            attempt.save()

                        # Add answers for this attempt (random number of answered questions)
                        num_questions = exam.question_count
                        max_answers = min(num_questions, 4)
                        answered_count = random.randint(1, max_answers) if max_answers >= 1 else 0
                        if answered_count > 0:
                            answered_question_ids = random.sample(
                                list(range(num_questions)),
                                k=answered_count,
                            )
                        else:
                            answered_question_ids = []

                        for q_idx in answered_question_ids:
                            # Get the question and its correct choice
                            question = exam.questions.all()[q_idx]
                            correct_choice = question.choices.filter(is_correct=True).first()

                            # Student may or may not get it right
                            student_guesses_correct = random.random() > 0.3  # 70% chance correct

                            StudentAnswer.objects.create(
                                attempt=attempt,
                                question=question,
                                selected_choice=(
                                    correct_choice
                                    if student_guesses_correct
                                    else random.choice(question.choices.all())
                                ),
                                is_correct=correct_choice
                                == (
                                    correct_choice
                                    if student_guesses_correct
                                    else random.choice(question.choices.all())
                                ),
                                answered_at=fake.date_time_between(
                                    start_date=attempt_start, end_date="now"
                                )
                                if attempt.is_completed
                                else None,
                            )

                        attempt_count += 1

            self.stdout.write(f"Created {attempt_count} exam attempts with answers")

            # ==========================================
            # 6. Create Exam Assignment Dates
            # ==========================================
            self.stdout.write("Creating exam assignment dates...")
            for school in schools:
                school_exams = [e for e in exams_created if e.school == school]
                school_classes = [c for c in classes_created if c.school == school]

                for exam in school_exams:
                    # Assign exam to 2-3 classes
                    assigned_classes = random.sample(
                        school_classes, k=random.randint(2, min(3, len(school_classes)))
                    )
                    for student_class in assigned_classes:
                        assigned_at = fake.date_time_between(
                            start_date=-timedelta(days=60), end_date="now"
                        )
                        ExamAssignmentDate.objects.create(
                            exam=exam,
                            student_class=student_class,
                            assigned_at=assigned_at,
                        )

            self.stdout.write("Exam assignment dates created")

        self.stdout.write(
            self.style.SUCCESS(
                "\n=== DATABASE SEEDED SUCCESSFULLY ===\n"
            )
        )
        self.stdout.write(
            f"Summary:\n"
            f"  - Schools: 2\n"
            f"  - Users: {len(users)}\n"
            f"    - Admins: {len([u for u in users if u.role == 'admin'])}\n"
            f"    - Teachers: {len([u for u in users if u.role == 'teacher'])}\n"
            f"    - Students: {len([u for u in users if u.role == 'student'])}\n"
            f"  - Student Classes: {len(classes_created)}\n"
            f"  - Exams: {len(exams_created)}\n"
            f"  - Exam Attempts: {attempt_count}\n"
            f"  - Assignment Dates: calculated per exam/class combo"
        )