from imports import uniform, randint, random, ExaminerMood, PHI


class HighSchoolMembers:
    """
    Родительский класс для экзаменаторов и студентов
    """

    def __init__(self, fio: str) -> None:
        """
        Args:
            fio: Строка вида 'Имя' 'Пол' (Например 'Иван М')
        """

        self._fio = fio.split()[0]
        self._gender = fio.split()[1]

    @property
    def fio(self):
        return self._fio

    @property
    def gender(self):
        return self._gender


class Student(HighSchoolMembers):
    """
    Дочерний класс (Наследуется от 'HighSchoolMembers')
    Хранится информация о студенте
    """

    def __init__(self, fio: str) -> None:
        """
        Args:
            fio: Строка вида 'Имя' 'Пол' (Например 'Иван М')
        """
        super().__init__(fio)


class Examiner(HighSchoolMembers):
    """
    Дочерний класс (Наследуется от 'HighSchoolMembers')
    Хранится информация об экзаменаторе
    """

    def __init__(self, fio: str) -> None:
        """
        Args:
            fio: Строка вида 'Имя' 'Пол' (Например 'Иван М')
        """

        super().__init__(fio)
        self._mood = self.generate_mood()

        self._coffee_break = randint(12, 18)
        self.exam_time = uniform(len(fio.split()[0]) - 1, len(fio.split()[0]) + 1)

    def generate_mood(self) -> ExaminerMood:
        """
        Returns:
            Случайно сгенерированное настроение экзаменатора
        """

        prob = random()
        if prob < 1 / 8:
            return ExaminerMood.BAD
        elif prob < 1 / 4:
            return ExaminerMood.GOOD
        else:
            return ExaminerMood.NEUTRAL

    @property
    def mood(self):
        return self._mood

    @mood.setter
    def mood(self, value):
        self._mood = value

    @property
    def coffee_break(self) -> int:
        return self._coffee_break


class Exam:
    """
    Хранит всю основную информацию и методы для проведения экзамена
    """

    def __init__(self, st: Student, ex: Examiner, qu: str) -> None:
        self._student = st
        self._examiner = ex
        self._gender = {"st": st.gender, "ex": ex.gender}

        self._question = qu

    @staticmethod
    def golden_ratio_loop(gen: str, question: str) -> tuple[dict, range]:
        """
        Основная задача формирование словаря, где для каждого слова из вопроса
        будет рассчитана вероятность того, что именно его выберут

        Args:
            gen: Пол
            question: Экзаменационный вопрос

        Returns:
            Слово из вопроса(Ключ), вероятность того, что именно его выберут(Значение)
            А то, по какому диапазону требуется проходиться по слову
        """

        idx = range(len(question)) if gen == "М" else range(len(question) - 1, -1, -1)

        probs = dict()
        remain = 1.0
        for i in idx[:-1]:
            right_range = remain / PHI
            probs[i] = right_range
            remain -= right_range

        probs[idx[-1]] = remain

        return probs, idx

    @staticmethod
    def answers(gen: str, question: str, is_st: bool) -> set:
        """
        Основная задача формирование словаря, где для каждого слова из вопроса
        будет рассчитана вероятность того, что именно его выберут

        Args:
            gen: Пол
            question: Экзаменационный вопрос
            is_st: Флаг, который определяет, идёт ли выборка слов
                   для студента или экзаменатора

        Returns:
            Множество выбранных слов
        """
        probs, idx = Exam.golden_ratio_loop(gen, question)

        right_answers = set()
        empty_right_answers = True

        while empty_right_answers:
            for i in idx:
                if random() <= probs[i] and question[i] not in right_answers:
                    right_answers.add(question[i])

                if is_st and len(right_answers) == 1:
                    return right_answers
                if right_answers and random() < 1 / 3:
                    break

            if right_answers:
                empty_right_answers = False

        return right_answers

    def exam_process(self) -> bool:
        """
        В зависимости от настроения экзаменатора, а также от того, является ли множество ответов студента
        подмножеством выбранных слов экзаменаторов, определяет успешность сдачи экзамена

        Returns:
             True(Если экзамен сдан), False(Если экзамен не сдан)
        """

        match self._examiner.mood:
            case ExaminerMood.GOOD:
                return True

            case ExaminerMood.BAD:
                return False

            case ExaminerMood.NEUTRAL:
                ex_answer = Exam.answers(self._examiner.gender, self._question, False)
                st_answer = Exam.answers(self._examiner.gender, self._question, True)

                return st_answer.issubset(ex_answer)
