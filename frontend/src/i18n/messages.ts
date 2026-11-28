import type { UiLang } from '../lib/i18n'

/**
 * UI strings (site chrome only). Content such as skill names and questions
 * comes translated from the API with its own `translation` label.
 *
 * `de` and `uk` are machine-written and not yet reviewed; the language
 * switcher shows a machine-translation badge while they are selected.
 * Backend error messages and misconception descriptions are English only.
 *
 * `Messages` forces every language to define every key (compile error otherwise).
 */
export const en = {
  'nav.tryDiagnostic': 'Try diagnostic',
  'nav.teacherView': 'Teacher view',
  'nav.language': 'Site language',
  'footer.note': 'SecondChance · Demo data is fictional; demo cohort answers are simulated',

  'home.kicker': 'hackaTUM 2026 · IMC Trading Charity Challenge',
  'home.title': 'Find the missing link in a learner’s math journey.',
  'home.intro':
    'EduBridge’s SecondChance diagnostic is designed to help tutors identify foundational gaps quickly, so their time can go to the right practice. Content is machine-translated and not yet reviewed by teachers.',
  'home.graphTitle': 'Skill graph ({count} MVP skills)',

  'test.title': 'Five-minute diagnostic',
  'test.intro':
    'Use a code or nickname, never a real name. Learners join the fictional DEMO cohort.',
  'test.alias': 'Alias',
  'test.aliasPlaceholder': 'e.g. Lion-7',
  'test.ageGroup': 'Age group',
  'test.diagnosisLanguage': 'Diagnosis language',
  'test.placementNote':
    'The check starts one band below the age group and places by skill, never by age.',
  'test.start': 'Start',
  'test.answerSaved': 'Answer saved ({count} so far).',
  'test.complete': 'Diagnostic complete.',
  'test.seeNextSteps': 'See your next steps',
  'test.graphTitle': 'Graph state updates',
  'test.startError': 'Could not start session.',
  'test.submitError': 'Could not submit answer.',
  'ageBand.option': 'Ages {ages} (school years {years})',
  'ageBand.noContent': 'no extra content yet',

  'question.next': 'Next',
  'question.noTimeLimit': 'Take your time, there is no time limit.',
  'question.typeAnswer': 'Type your answer',
  'question.yourAnswer': 'Your answer',

  'visual.unavailable': 'This picture can’t be shown yet. Please tell your tutor.',
  'visual.dots': 'Picture of dots to count',
  'visual.parts': 'A shape divided into equal parts, some of them shaded',
  'visual.grid': 'Coordinate grid with lettered points',
  'visual.barChart': 'Bar chart',
  'visual.shapes': 'Numbered shapes',

  'nextSteps.title': 'Well done, you finished!',
  'nextSteps.notFinished':
    'This check isn’t finished yet. Go back and answer the remaining questions.',
  'nextSteps.loadError': 'Could not load next steps.',
  'nextSteps.forTutors': 'For tutors:',
  'nextSteps.fullResult': 'full diagnostic result →',

  'result.kicker': 'Tutor view',
  'result.title': 'Learning profile',
  'result.titleFor': 'Learning profile for {alias}',
  'result.simulatedTag': '(simulated)',
  'result.simulatedPrefix': 'SIMULATED learner · ',
  'result.explanation': 'Explanation ({source})',
  'result.rootCauses': 'Root cause(s):',
  'result.noneIdentified': 'none identified',
  'result.questionsAsked': '{count} questions',
  'result.stoppedComplete': 'diagnostic complete',
  'result.stoppedMax': 'stopped at the question limit',
  'result.path': 'Recommended learning path',
  'result.blocked': 'Blocked (wait for the gaps below them)',
  'result.unverified': 'Not checked (the run stopped first)',
  'result.languageBarrier': 'Reading may be the barrier',
  'result.languageBarrierText': 'Number version right, word version wrong in:',
  'result.graph': 'Skill graph',
  'result.answersPerStrand': 'Answers per strand',
  'result.versions': 'Content {content} · engine {engine}',
  'result.loading': 'Loading result…',
  'result.loadError': 'Could not load result.',

  'plan.noGaps': 'No gaps found in the skills that were checked.',
  'plan.reason.root_cause': 'Root cause',
  'plan.reason.blocked_by': 'Blocked by a gap',
  'plan.reason.unverified_prerequisites': 'Prerequisites unverified',
  'plan.practice': '≈ {count} practice items (placeholder heuristic)',

  'resources.placeholderTitle': 'Practice resource for {name} ({id})',
  'resources.placeholderBody':
    'Being curated. Links (e.g. Khan Academy) appear here once a person has checked them.',
  'resources.newTab': '(opens in a new tab)',
  'resources.linkPending': '(link pending)',
  'resources.fallbackTitle': 'Practice resource',

  'profile.rightOfTotal': '{right} / {total} right',
  'profile.valueText': '{right} of {total} right',
  'profile.notAsked': 'Not asked',
  'profile.empty': 'No skills assessed.',

  'teacher.kicker': 'Teacher view · DEMO cohort · fictional learners, SIMULATED answers',
  'teacher.title': 'Class skill snapshot',
  'teacher.loading': 'Loading cohort…',
  'teacher.loadError': 'Could not load class.',
  'teacher.simulatedNote':
    'Rows marked “Simulated” were answered by synthetic learners through the real engine. They are demo data, not real learner outcomes.',

  'heatmap.learner': 'Learner',
  'heatmap.rootCauses': 'Root causes',
  'heatmap.noSession': 'no finished session',

  'state.unknown': 'unknown',
  'state.probing': 'probing now',
  'state.assessed': 'assessed',
  'state.mastered': 'mastered',
  'state.inferred_mastered': 'inferred mastered',
  'state.gap': 'gap',
  'state.blocked': 'blocked',

  'badge.machine': 'Machine translation, not yet reviewed ({lang})',
  'badge.machineShort': 'Machine translation ({lang})',
  'badge.machineTitle': 'Machine translation, not yet reviewed by a teacher',

  'sim.title': 'Simulated learner',
  'sim.body':
    'These answers were generated by a synthetic learner through the real engine. They are not a real child’s outcome.',
  'sim.chip': 'Simulated',

  'graph.loading': 'Loading skill graph…',
  'graph.loadError': 'Could not load skills.',
  'graph.machineMark': 'machine translation',
  'graph.zoomHint': 'Scroll to zoom · drag to move · ⤢ to fit',

  'strand.N': 'Number',
  'strand.F': 'Fractions',
  'strand.R': 'Ratio',
  'strand.A': 'Algebra',
  'strand.G': 'Geometry',
  'strand.D': 'Data',
  'strand.P': 'Text Problems',

  'common.loading': 'Loading…',
} as const

export type MessageKey = keyof typeof en
export type Messages = { [K in MessageKey]: string }

export const de: Messages = {
  'nav.tryDiagnostic': 'Diagnose testen',
  'nav.teacherView': 'Lehrkraft-Ansicht',
  'nav.language': 'Sprache der Website',
  'footer.note':
    'SecondChance · Demodaten sind fiktiv; die Antworten der Demo-Gruppe sind simuliert',

  'home.kicker': 'hackaTUM 2026 · IMC Trading Charity Challenge',
  'home.title': 'Finde die fehlende Stelle im Mathe-Weg eines Kindes.',
  'home.intro':
    'Die SecondChance-Diagnose von EduBridge hilft Lernbegleitungen, grundlegende Lücken schnell zu finden, damit ihre Zeit in die richtige Übung fließt. Die Inhalte sind maschinell übersetzt und noch nicht von Lehrkräften geprüft.',
  'home.graphTitle': 'Kompetenzgraph ({count} MVP-Kompetenzen)',

  'test.title': 'Fünf-Minuten-Diagnose',
  'test.intro':
    'Nutze einen Code oder Spitznamen, nie einen echten Namen. Lernende treten der fiktiven DEMO-Gruppe bei.',
  'test.alias': 'Alias',
  'test.aliasPlaceholder': 'z. B. Lion-7',
  'test.ageGroup': 'Altersgruppe',
  'test.diagnosisLanguage': 'Sprache der Diagnose',
  'test.placementNote':
    'Die Prüfung beginnt eine Stufe unter der Altersgruppe und ordnet nach Kompetenz ein, nie nach Alter.',
  'test.start': 'Starten',
  'test.answerSaved': 'Antwort gespeichert (bisher {count}).',
  'test.complete': 'Diagnose abgeschlossen.',
  'test.seeNextSteps': 'Deine nächsten Schritte ansehen',
  'test.graphTitle': 'Zustand des Graphen',
  'test.startError': 'Die Sitzung konnte nicht gestartet werden.',
  'test.submitError': 'Die Antwort konnte nicht gesendet werden.',
  'ageBand.option': '{ages} Jahre (Klasse {years})',
  'ageBand.noContent': 'noch keine zusätzlichen Inhalte',

  'question.next': 'Weiter',
  'question.noTimeLimit': 'Lass dir Zeit, es gibt kein Zeitlimit.',
  'question.typeAnswer': 'Antwort eingeben',
  'question.yourAnswer': 'Deine Antwort',

  'visual.unavailable':
    'Dieses Bild kann noch nicht angezeigt werden. Bitte sag deiner Lernbegleitung Bescheid.',
  'visual.dots': 'Bild mit Punkten zum Zählen',
  'visual.parts': 'Eine Form in gleich große Teile geteilt, einige davon gefärbt',
  'visual.grid': 'Koordinatengitter mit Punkten, die Buchstaben tragen',
  'visual.barChart': 'Balkendiagramm',
  'visual.shapes': 'Nummerierte Formen',

  'nextSteps.title': 'Gut gemacht, du bist fertig!',
  'nextSteps.notFinished':
    'Diese Prüfung ist noch nicht fertig. Geh zurück und beantworte die restlichen Fragen.',
  'nextSteps.loadError': 'Die nächsten Schritte konnten nicht geladen werden.',
  'nextSteps.forTutors': 'Für Lernbegleitungen:',
  'nextSteps.fullResult': 'vollständiges Diagnoseergebnis →',

  'result.kicker': 'Ansicht für Lernbegleitungen',
  'result.title': 'Lernprofil',
  'result.titleFor': 'Lernprofil von {alias}',
  'result.simulatedTag': '(simuliert)',
  'result.simulatedPrefix': 'SIMULIERTE lernende Person · ',
  'result.explanation': 'Erklärung ({source})',
  'result.rootCauses': 'Ursache(n):',
  'result.noneIdentified': 'keine gefunden',
  'result.questionsAsked': '{count} Fragen',
  'result.stoppedComplete': 'Diagnose vollständig',
  'result.stoppedMax': 'am Fragenlimit beendet',
  'result.path': 'Empfohlener Lernweg',
  'result.blocked': 'Blockiert (erst die Lücken darunter schließen)',
  'result.unverified': 'Nicht geprüft (der Durchlauf endete vorher)',
  'result.languageBarrier': 'Das Lesen könnte die Hürde sein',
  'result.languageBarrierText': 'Zahlenversion richtig, Textversion falsch bei:',
  'result.graph': 'Kompetenzgraph',
  'result.answersPerStrand': 'Antworten pro Bereich',
  'result.versions': 'Inhalte {content} · Engine {engine}',
  'result.loading': 'Ergebnis wird geladen…',
  'result.loadError': 'Das Ergebnis konnte nicht geladen werden.',

  'plan.noGaps': 'In den geprüften Kompetenzen wurden keine Lücken gefunden.',
  'plan.reason.root_cause': 'Ursache',
  'plan.reason.blocked_by': 'Durch eine Lücke blockiert',
  'plan.reason.unverified_prerequisites': 'Voraussetzungen ungeprüft',
  'plan.practice': '≈ {count} Übungsaufgaben (vorläufige Faustregel)',

  'resources.placeholderTitle': 'Übungsmaterial für {name} ({id})',
  'resources.placeholderBody':
    'Wird zusammengestellt. Links (z. B. Khan Academy) erscheinen hier, sobald eine Person sie geprüft hat.',
  'resources.newTab': '(öffnet in einem neuen Tab)',
  'resources.linkPending': '(Link folgt)',
  'resources.fallbackTitle': 'Übungsmaterial',

  'profile.rightOfTotal': '{right} / {total} richtig',
  'profile.valueText': '{right} von {total} richtig',
  'profile.notAsked': 'Nicht gefragt',
  'profile.empty': 'Keine Kompetenzen geprüft.',

  'teacher.kicker':
    'Lehrkraft-Ansicht · DEMO-Gruppe · fiktive Lernende, SIMULIERTE Antworten',
  'teacher.title': 'Kompetenzüberblick der Gruppe',
  'teacher.loading': 'Gruppe wird geladen…',
  'teacher.loadError': 'Die Gruppe konnte nicht geladen werden.',
  'teacher.simulatedNote':
    'Mit „Simuliert“ markierte Zeilen wurden von synthetischen Lernenden über die echte Engine beantwortet. Es sind Demodaten, keine echten Lernergebnisse.',

  'heatmap.learner': 'Lernende Person',
  'heatmap.rootCauses': 'Ursachen',
  'heatmap.noSession': 'keine abgeschlossene Sitzung',

  'state.unknown': 'unbekannt',
  'state.probing': 'wird geprüft',
  'state.assessed': 'geprüft',
  'state.mastered': 'beherrscht',
  'state.inferred_mastered': 'vermutlich beherrscht',
  'state.gap': 'Lücke',
  'state.blocked': 'blockiert',

  'badge.machine': 'Maschinelle Übersetzung, noch nicht geprüft ({lang})',
  'badge.machineShort': 'Maschinelle Übersetzung ({lang})',
  'badge.machineTitle': 'Maschinelle Übersetzung, noch nicht von einer Lehrkraft geprüft',

  'sim.title': 'Simulierte lernende Person',
  'sim.body':
    'Diese Antworten hat eine synthetische lernende Person über die echte Engine erzeugt. Sie sind kein Ergebnis eines echten Kindes.',
  'sim.chip': 'Simuliert',

  'graph.loading': 'Kompetenzgraph wird geladen…',
  'graph.loadError': 'Die Kompetenzen konnten nicht geladen werden.',
  'graph.machineMark': 'maschinelle Übersetzung',
  'graph.zoomHint': 'Scrollen zum Zoomen · ziehen zum Verschieben · ⤢ zum Einpassen',

  'strand.N': 'Zahlen',
  'strand.F': 'Brüche',
  'strand.R': 'Verhältnisse',
  'strand.A': 'Algebra',
  'strand.G': 'Geometrie',
  'strand.D': 'Daten',
  'strand.P': 'Textaufgaben',

  'common.loading': 'Wird geladen…',
}

export const uk: Messages = {
  'nav.tryDiagnostic': 'Пройти діагностику',
  'nav.teacherView': 'Для вчителя',
  'nav.language': 'Мова сайту',
  'footer.note':
    'SecondChance · Демодані вигадані; відповіді демогрупи змодельовані',

  'home.kicker': 'hackaTUM 2026 · IMC Trading Charity Challenge',
  'home.title': 'Знайдіть відсутню ланку в математичному шляху учня.',
  'home.intro':
    'Діагностика SecondChance від EduBridge допомагає репетиторам швидко знаходити базові прогалини, щоб їхній час ішов на потрібну практику. Вміст перекладено машинно, і вчителі його ще не перевірили.',
  'home.graphTitle': 'Граф навичок ({count} навичок MVP)',

  'test.title': 'П’ятихвилинна діагностика',
  'test.intro':
    'Використовуйте код або псевдонім, ніколи не справжнє ім’я. Учні приєднуються до вигаданої групи DEMO.',
  'test.alias': 'Псевдонім',
  'test.aliasPlaceholder': 'напр. Lion-7',
  'test.ageGroup': 'Вікова група',
  'test.diagnosisLanguage': 'Мова діагностики',
  'test.placementNote':
    'Перевірка починається на один рівень нижче вікової групи й визначає рівень за навичками, а не за віком.',
  'test.start': 'Почати',
  'test.answerSaved': 'Відповідь збережено (поки що {count}).',
  'test.complete': 'Діагностику завершено.',
  'test.seeNextSteps': 'Переглянути наступні кроки',
  'test.graphTitle': 'Стан графа',
  'test.startError': 'Не вдалося почати сесію.',
  'test.submitError': 'Не вдалося надіслати відповідь.',
  'ageBand.option': '{ages} років ({years} клас)',
  'ageBand.noContent': 'додаткового вмісту ще немає',

  'question.next': 'Далі',
  'question.noTimeLimit': 'Не поспішай, обмеження часу немає.',
  'question.typeAnswer': 'Введи відповідь',
  'question.yourAnswer': 'Твоя відповідь',

  'visual.unavailable': 'Цей малюнок поки не можна показати. Скажи про це своєму репетитору.',
  'visual.dots': 'Малюнок із крапками для лічби',
  'visual.parts': 'Фігура, поділена на рівні частини, деякі з них зафарбовані',
  'visual.grid': 'Координатна сітка з точками, позначеними літерами',
  'visual.barChart': 'Стовпчикова діаграма',
  'visual.shapes': 'Пронумеровані фігури',

  'nextSteps.title': 'Чудово, усе готово!',
  'nextSteps.notFinished':
    'Цю перевірку ще не завершено. Повернися й дай відповідь на решту запитань.',
  'nextSteps.loadError': 'Не вдалося завантажити наступні кроки.',
  'nextSteps.forTutors': 'Для репетиторів:',
  'nextSteps.fullResult': 'повний результат діагностики →',

  'result.kicker': 'Для репетитора',
  'result.title': 'Профіль навчання',
  'result.titleFor': 'Профіль навчання: {alias}',
  'result.simulatedTag': '(змодельовано)',
  'result.simulatedPrefix': 'ЗМОДЕЛЬОВАНИЙ учень · ',
  'result.explanation': 'Пояснення ({source})',
  'result.rootCauses': 'Першопричина(и):',
  'result.noneIdentified': 'не виявлено',
  'result.questionsAsked': 'Запитань: {count}',
  'result.stoppedComplete': 'діагностику завершено',
  'result.stoppedMax': 'зупинено на ліміті запитань',
  'result.path': 'Рекомендований шлях навчання',
  'result.blocked': 'Заблоковано (спершу закрийте прогалини нижче)',
  'result.unverified': 'Не перевірено (перевірка завершилася раніше)',
  'result.languageBarrier': 'Перешкодою може бути читання',
  'result.languageBarrierText': 'Числова версія правильна, текстова неправильна в:',
  'result.graph': 'Граф навичок',
  'result.answersPerStrand': 'Відповіді за розділами',
  'result.versions': 'Вміст {content} · рушій {engine}',
  'result.loading': 'Завантаження результату…',
  'result.loadError': 'Не вдалося завантажити результат.',

  'plan.noGaps': 'У перевірених навичках прогалин не знайдено.',
  'plan.reason.root_cause': 'Першопричина',
  'plan.reason.blocked_by': 'Заблоковано прогалиною',
  'plan.reason.unverified_prerequisites': 'Передумови не перевірено',
  'plan.practice': '≈ {count} вправ (попередня оцінка)',

  'resources.placeholderTitle': 'Матеріал для практики: {name} ({id})',
  'resources.placeholderBody':
    'Добирається. Посилання (напр. Khan Academy) з’являться тут, щойно людина їх перевірить.',
  'resources.newTab': '(відкривається в новій вкладці)',
  'resources.linkPending': '(посилання буде згодом)',
  'resources.fallbackTitle': 'Матеріал для практики',

  'profile.rightOfTotal': '{right} / {total} правильно',
  'profile.valueText': '{right} з {total} правильно',
  'profile.notAsked': 'Не запитувалося',
  'profile.empty': 'Жодної навички не перевірено.',

  'teacher.kicker': 'Для вчителя · група DEMO · вигадані учні, ЗМОДЕЛЬОВАНІ відповіді',
  'teacher.title': 'Огляд навичок групи',
  'teacher.loading': 'Завантаження групи…',
  'teacher.loadError': 'Не вдалося завантажити групу.',
  'teacher.simulatedNote':
    'Рядки з позначкою «Змодельовано» заповнили синтетичні учні через справжній рушій. Це демодані, а не справжні результати учнів.',

  'heatmap.learner': 'Учень',
  'heatmap.rootCauses': 'Першопричини',
  'heatmap.noSession': 'немає завершеної сесії',

  'state.unknown': 'невідомо',
  'state.probing': 'перевіряється',
  'state.assessed': 'перевірено',
  'state.mastered': 'засвоєно',
  'state.inferred_mastered': 'імовірно засвоєно',
  'state.gap': 'прогалина',
  'state.blocked': 'заблоковано',

  'badge.machine': 'Машинний переклад, ще не перевірено ({lang})',
  'badge.machineShort': 'Машинний переклад ({lang})',
  'badge.machineTitle': 'Машинний переклад, вчитель його ще не перевірив',

  'sim.title': 'Змодельований учень',
  'sim.body':
    'Ці відповіді створив синтетичний учень через справжній рушій. Це не результат справжньої дитини.',
  'sim.chip': 'Змодельовано',

  'graph.loading': 'Завантаження графа навичок…',
  'graph.loadError': 'Не вдалося завантажити навички.',
  'graph.machineMark': 'машинний переклад',
  'graph.zoomHint': 'Прокрутіть для масштабування · перетягніть для переміщення · ⤢ щоб вмістити',

  'strand.N': 'Числа',
  'strand.F': 'Дроби',
  'strand.R': 'Відношення',
  'strand.A': 'Алгебра',
  'strand.G': 'Геометрія',
  'strand.D': 'Дані',
  'strand.P': 'Текстові задачі',

  'common.loading': 'Завантаження…',
}

export const messages: Record<UiLang, Messages> = { en, de, uk }
