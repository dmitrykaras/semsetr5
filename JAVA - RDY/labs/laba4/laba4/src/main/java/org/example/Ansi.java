/**
 * Вспомогательный класс: цвета, рамки и тд
 */
final class Ansi {
    /** Если false — все цвета отключаются */
    static boolean enabled = true;

    static final String RESET   = "\u001B[0m";
    static final String BOLD    = "\u001B[1m";
    static final String RED     = "\u001B[91m";
    static final String GREEN   = "\u001B[92m";
    static final String YELLOW  = "\u001B[93m";
    static final String BLUE    = "\u001B[94m";
    static final String MAGENTA = "\u001B[95m";
    static final String CYAN    = "\u001B[96m";
    static final String GRAY    = "\u001B[90m";

    /** Номера ANSI-цветов фона для разных задач для диаграммы */
    private static final int[] BACKGROUND = {46, 45, 43, 42, 44, 41};

    private Ansi() { }

    static String paint(String color, String text) {
        return enabled ? color + text + RESET : text;
    }

    /** Текст чёрными буквами на цветном фоне для диаграммы Ганта */
    static String block(int index, String text) {
        if (!enabled) {
            return text;
        }
        int color = BACKGROUND[index % BACKGROUND.length];
        return "\u001B[30;" + color + "m" + text + RESET;
    }

    /** Заголовок в рамке */
    static void box(String text) {
        String line = "═".repeat(text.length() + 4);
        System.out.println(paint(BOLD + CYAN, "╔" + line + "╗"));
        System.out.println(paint(BOLD + CYAN, "║  " + text + "  ║"));
        System.out.println(paint(BOLD + CYAN, "╚" + line + "╝"));
    }

    /** Подзаголовок-разделитель */
    static void section(String text) {
        System.out.println();
        System.out.println(paint(BOLD + YELLOW, "━━━ " + text + " ━━━"));
    }
}
