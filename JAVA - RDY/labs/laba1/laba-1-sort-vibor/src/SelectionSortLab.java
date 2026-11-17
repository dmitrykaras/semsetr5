import java.io.File;
import java.io.FileNotFoundException;
import java.io.FileWriter;
import java.io.IOException;
import java.util.Arrays;
import java.util.Random;
import java.util.Scanner;

public class SelectionSortLab {

    public static void main(String[] args) {
        Scanner scanner = new Scanner(System.in);

        // Автоматическое создание тестовых файлов, если их еще нет
        createSampleFilesIfNotExist();

        while (true) {
            System.out.println("  Лабораторная работа: сортировка выбором   ");
            System.out.println("1. Использовать готовые данные из файла");
            System.out.println("2. Ручной ввод с клавиатуры");
            System.out.println("0. Выйти из программы");
            System.out.print("Ваш выбор (0-2): ");

            int mainChoice = readIntInput(scanner);

            if (mainChoice == 0) {
                System.out.println("Завершение работы программы");
                break;
            }

            int[] array = null;

            if (mainChoice == 1) {
                System.out.println("\nВыберите размер файла с данными:");
                System.out.println("1. Маленький файл (10 элементов)");
                System.out.println("2. Средний файл (100 элементов)");
                System.out.println("3. Большой файл (1000 элементов)");
                System.out.print("Ваш выбор (1-3): ");

                int fileChoice = readIntInput(scanner);
                String filename;

                switch (fileChoice) {
                    case 1:
                        filename = "data_small.txt";
                        break;
                    case 2:
                        filename = "data_medium.txt";
                        break;
                    case 3:
                        filename = "data_large.txt";
                        break;
                    default:
                        System.out.println("Неверный выбор. По умолчанию выбран маленький файл.");
                        filename = "data_small.txt";
                        break;
                }

                array = readArrayFromFile(filename);

            } else if (mainChoice == 2) {
                System.out.print("\nВведите количество элементов массива (N): ");
                int size = readIntInput(scanner);
                while (size <= 0) {
                    System.out.print("Размер массива должен быть больше 0. Повторите ввод: ");
                    size = readIntInput(scanner);
                }

                array = new int[size];
                System.out.println("Введите " + size + " целых чисел (через пробел или Enter):");
                for (int i = 0; i < size; i++) {
                    array[i] = readIntInput(scanner);
                }
            } else {
                System.out.println("Ошибка: неверный пункт меню. Попробуйте снова.");
                continue;
            }

            if (array == null || array.length == 0) {
                System.out.println("Ошибка: массив пуст или данные не удалось загрузить.");
                continue;
            }

            // Вывод исходных данных
            System.out.println("\n---------------------------------------------");
            System.out.println("Размер массива: " + array.length + " элементов");
            printArray("Исходный массив", array);

            // Сортировка выбором
            selectionSort(array);

            // Вывод отсортированных данных
            printArray("Отсортированный массив", array);
            System.out.println("---------------------------------------------");
        }

        scanner.close();
    }

    // Алгоритм сортировки выбором по возрастанию
    public static void selectionSort(int[] array) {
        int n = array.length;

        // Разделяем массив на две части: отсортированную и неупорядоченную (начиная с i)
        for (int i = 0; i < n - 1; i++) {
            int minIndex = i;

            // Ищем индекс наименьшего числа
            for (int j = i + 1; j < n; j++) {
                // Сравнение
                if (array[j] < array[minIndex]) {
                    minIndex = j;
                }
            }

            // swap
            if (minIndex != i) {
                int temp = array[minIndex];
                array[minIndex] = array[i];
                array[i] = temp;
            }
        }
    }

    // Чтение массива чисел из .txt файла без использования коллекций
    public static int[] readArrayFromFile(String filename) {
        File file = new File(filename);
        if (!file.exists()) {
            System.out.println("Ошибка: файл " + filename + " не найден!");
            return new int[0];
        }

        try {
            int count = 0;
            Scanner countScanner = new Scanner(file);
            while (countScanner.hasNextInt()) {
                count++;
                countScanner.nextInt();
            }
            countScanner.close();

            int[] result = new int[count];

            Scanner dataScanner = new Scanner(file);
            for (int i = 0; i < count; i++) {
                result[i] = dataScanner.nextInt();
            }
            dataScanner.close();

            return result;

        } catch (FileNotFoundException e) {
            System.out.println("Ошибка при чтении файла: " + e.getMessage());
            return new int[0];
        }
    }

     // Вывод массива с ограничением предпросмотра для больших массивов
    private static void printArray(String label, int[] array) {
        if (array.length <= 20) {
            System.out.println(label + ": " + Arrays.toString(array));
        } else {
            int[] preview = Arrays.copyOf(array, 20);
            System.out.println(label + " (первые 20 элементов): "
                    + Arrays.toString(preview) + " ... [всего " + array.length + " элементов]");
        }
    }

    // Вспомогательный метод считывания чисел с клавиатуры с зашитой от нечислового ввода
    private static int readIntInput(Scanner scanner) {
        while (!scanner.hasNextInt()) {
            System.out.print("Ошибка! Введите целое число: ");
            scanner.next();
        }
        return scanner.nextInt();
    }

    // Генератор данных
    private static void createSampleFilesIfNotExist() {
        createFileIfMissing("data_small.txt", 10);
        createFileIfMissing("data_medium.txt", 100);
        createFileIfMissing("data_large.txt", 1000);
    }

    private static void createFileIfMissing(String filename, int count) {
        File file = new File(filename);
        if (!file.exists()) {
            try (FileWriter writer = new FileWriter(file)) {
                Random random = new Random();
                for (int i = 0; i < count; i++) {
                    writer.write((random.nextInt(2001) - 1000) + (i < count - 1 ? " " : ""));
                }
            } catch (IOException e) {
                System.out.println("Не удалось создать файл " + filename + ": " + e.getMessage());
            }
        }
    }
}