from imports import ExaminerState, StudentState, sample
from multiprocessing.managers import DictProxy
from multiprocessing import Process, Manager
from prettytable import PrettyTable
import classes
import time
import os

QUESTIONS_PER_EXAM = 3
SUCCESS_PRECENT = 85
PASS_RANGE = 2
COFFEE_BREAK_TIME = 30


def get_info_from_files() -> tuple[list, list, dict]:
    """
    Принимает данные из трёх txt файлов, записывает в коллекции

    Returns:
        Коллекции куда записали данные из txt файлов
    """

    with open("students.txt", "r", encoding="utf-8") as st:
        students = [line.strip() for line in st]

    with open("examiners.txt", "r", encoding="utf-8") as ex:
        examiners = [line.strip() for line in ex]

    with open("questions.txt", "r", encoding="utf-8") as qu:
        questions = {line.strip(): 0 for line in qu}

    return students, examiners, questions


def exam_process(
    queue: list[str], st: DictProxy, ex: DictProxy, qu: DictProxy, ex_name: str
) -> None:
    """
    Имитирует процесс экзамена, в результате которого формируется итоговая статистика

    Args:
        queue: Список из имен студентов
        st: Информация о студенте
        ex: Информация об экзаменаторе
        qu: Экзаменационные вопросы(ключ) и то, сколько раз на них ответили(значение)
        ex_name: Имя экзаменатора для текущего экзамена
    """

    examiner = classes.Examiner(ex_name)
    coffee_break_taken = False

    exam_start_time = time.time()

    while True:
        try:
            student_name = queue.pop(0)
        except:
            break

        questions_for_current_exam = [
            list(qu.keys())[i] for i in sample(range(0, len(qu)), QUESTIONS_PER_EXAM)
        ]

        start_current_exam = time.time()
        student = classes.Student(student_name)

        ex[ex_name]["state"] = ExaminerState.BUSY
        ex[ex_name]["current_student"] = student.fio

        passed = 0
        for question in questions_for_current_exam:
            current_exam = classes.Exam(student, examiner, question)
            result = current_exam.exam_process()
            passed += result

            if result:
                qu[question] += 1

        sleep_time = examiner.exam_time
        step = 0.1

        elapsed = 0
        while elapsed < sleep_time:
            time.sleep(step)
            elapsed += step
            ex[ex_name]["exam_time"] = time.time() - exam_start_time

        st[student_name]["state"] = (
            StudentState.PASS if passed >= PASS_RANGE else StudentState.FAIL
        )
        st[student_name]["exam_time"] = time.time() - start_current_exam

        if st[student_name]["state"] == StudentState.FAIL:
            ex[ex_name]["student_failed"] += 1
        ex[ex_name]["student_count"] += 1

        if (
            not coffee_break_taken
            and time.time() - exam_start_time >= COFFEE_BREAK_TIME
        ):
            ex[ex_name]["state"] = ExaminerState.COFFE_BREAK
            time.sleep(examiner.coffee_break)
            coffee_break_taken = True

        ex[ex_name]["state"] = ExaminerState.FREE
        ex[ex_name]["current_student"] = "-"


def render_during_exam(st: DictProxy, ex: DictProxy, start_time: float) -> None:
    """
    Выводит промежуточную информацию об экзамене

    Args:
        st: Информация о студенте
        ex: Информация об экзаменаторе
        start_time: Время начала экзамена
    """

    order = {StudentState.QUEUE: 0, StudentState.PASS: 1, StudentState.FAIL: 2}

    st_info = PrettyTable()
    st_info.field_names = ["Студент", "Статус"]
    st_info_list = sorted(
        [
            [
                name,
                data["state"],
            ]
            for name, data in st.items()
        ],
        key=lambda x: order[x[1]],
    )
    st_info.add_rows(st_info_list)

    ex_info = PrettyTable()
    ex_info.field_names = [
        "Экзаменатор",
        "Текущий студент",
        "Всего студентов",
        "Завалил",
        "Время работы",
    ]
    ex_info.add_rows(
        [
            [
                name,
                data["current_student"],
                data["student_count"],
                data["student_failed"],
                f"{data['exam_time']:.2f}",
            ]
            for name, data in ex.items()
        ]
    )

    print(st_info, ex_info, sep="\n\n", end="\n\n")
    print(f"Осталось в очереди {len([st[name]['state'] for name in st.keys() 
                                     if st[name]['state'] == StudentState.QUEUE])}")
    print(f"Время с момента начала экзамена: {(time.time() - start_time):.2f}")


def get_extreme_students(st: DictProxy, state: StudentState) -> str:
    """
    В зависимости от переданного состояния, возвращает лучшего либо худшего студента

    Args:
        st: Информация о студенте
        state: Текущее состояние студента
    """

    times = [data["exam_time"] for data in st.values() if data["state"] == state]
    students = list()

    if times:
        needed_time = min(times)
        students.extend(
            name
            for name, data in st.items()
            if data["exam_time"] == needed_time and data["state"] == state
        )

    return ", ".join(students)


def render_final(
    st: DictProxy, ex: DictProxy, qu: DictProxy, start_time: float
) -> None:
    """
    Выводит итоговую информацию по экзамену

    Args:
        st: Информация о студенте
        ex: Информация об экзаменаторе
        qu: Экзаменационные вопросы(ключ) и то, сколько раз на них ответили(значение)
        start_time: Время начала экзамена
    """

    order = {StudentState.PASS: 0, StudentState.FAIL: 1}

    st_info = PrettyTable()
    st_info.field_names = ["Студент", "Статус"]
    st_info_list = sorted(
        [[name, data["state"]] for name, data in st.items()], key=lambda x: order[x[1]]
    )
    st_info.add_rows(st_info_list)

    ex_info = PrettyTable()
    ex_info.field_names = ["Экзаменатор", "Всего студентов", "Завалил", "Время работы"]
    ex_info.add_rows(
        [
            [
                name,
                data["student_count"],
                data["student_failed"],
                f"{data['exam_time']:.2f}",
            ]
            for name, data in ex.items()
        ]
    )

    best_students = get_extreme_students(st, StudentState.PASS)
    worst_students = get_extreme_students(st, StudentState.FAIL)

    passed_count = sum(
        [1 for data in st.values() if data["state"] == StudentState.PASS]
    )
    passed_percent = passed_count * 100 / len(st)
    conclusion = ("экзамен не удался", "экзамен удался")

    max_answered_question_count = max([value for value in qu.values()])
    max_answered_question = ", ".join(
        [
            question
            for question in qu.keys()
            if qu[question] == max_answered_question_count
        ]
    )

    failed_precent = min(
        [data["student_failed"] * 100 / data["student_count"] for data in ex.values()]
    )
    best_examiners = [
        name
        for name, data in ex.items()
        if data["student_failed"] * 100 / data["student_count"] == failed_precent
    ]

    print("\n")
    print(st_info, ex_info, sep="\n\n")
    print(
        f"Время с момента начала экзамена и до момента и его завершения: {(time.time() - start_time):.2f}"
    )
    print(f"Имена лучших студентов: {best_students}")
    print(f"Имена лучших экзаменаторов: {', '.join(best_examiners)}")
    print(f"Имена студентов, которых после экзамена отчислят: {worst_students}")
    print(f"Лучшие вопросы: {max_answered_question}")
    print(f"Вывод: {conclusion[passed_percent > SUCCESS_PRECENT]}")


def main():
    st_names, ex_names, qu = get_info_from_files()
    with Manager() as manager:

        queue = manager.list(st_names)
        qu = manager.dict(qu)

        students = manager.dict()
        for st in st_names:
            students[st] = manager.dict({"state": StudentState.QUEUE, "exam_time": 0})

        examiners = manager.dict()
        for ex in ex_names:
            examiners[ex] = manager.dict(
                {
                    "state": ExaminerState.BUSY,
                    "student_failed": 0,
                    "student_count": 0,
                    "current_student": "-",
                    "exam_time": 0,
                }
            )

        start_time = time.time()

        processes = list()
        for ex in ex_names:
            p = Process(target=exam_process, args=(queue, students, examiners, qu, ex))
            p.start()
            processes.append(p)

        while any(p.is_alive() for p in processes):
            os.system("cls" if os.name == "nt" else "clear")
            render_during_exam(students, examiners, start_time)
            time.sleep(0.5)
        os.system("cls" if os.name == "nt" else "clear")
        render_final(students, examiners, qu, start_time)

        for p in processes:
            p.join()


if __name__ == "__main__":
    main()
