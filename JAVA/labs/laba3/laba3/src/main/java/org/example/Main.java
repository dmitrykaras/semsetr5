package org.example;

import org.example.annotations.Callable;
import org.example.annotations.Component;
import org.reflections.Reflections;

import java.lang.reflect.Constructor;
import java.lang.reflect.Method;
import java.util.*;

public class Main {
    public static void main(String[] args) {
        // Поиск всех классов в пакете "org.example", помеченных аннотацией @Component
        Reflections reflections = new Reflections("org.example");
        Set<Class<?>> componentClasses = reflections.getTypesAnnotatedWith(Component.class);

        // Создание экземпляров классов с помощью рефлексии
        List<Object> instances = new ArrayList<>();
        for (Class<?> clazz : componentClasses) {
            try {
                // Получаем конструктор по умолчанию
                Constructor<?> constructor = clazz.getDeclaredConstructor();
                Object instance = constructor.newInstance();
                instances.add(instance);
            } catch (Exception e) {
                System.err.println("Ошибка при создании экземпляра класса " + clazz.getName() + ": " + e.getMessage());
            }
        }

        if (instances.isEmpty()) {
            System.out.println("Компоненты с аннотацией @Component не найдены.");
            return;
        }

        Scanner scanner = new Scanner(System.in);

        // Главный цикл консольного меню
        while (true) {
            System.out.println("\n=== СПИСОК ДОСТУПНЫХ КОМПОНЕНТОВ ===");
            for (int i = 0; i < instances.size(); i++) {
                Object inst = instances.get(i);
                Component compAnnotation = inst.getClass().getAnnotation(Component.class);
                String displayName = compAnnotation.value().isEmpty()
                        ? inst.getClass().getSimpleName()
                        : compAnnotation.value();
                System.out.printf("%d. %s (%s)%n", i + 1, displayName, inst.getClass().getSimpleName());
            }
            System.out.println("0. Выход");
            System.out.print("Выберите компонент: ");

            int classChoice = parseInput(scanner);
            if (classChoice == 0) {
                System.out.println("Завершение работы программы.");
                break;
            }

            if (classChoice < 1 || classChoice > instances.size()) {
                System.out.println("Неверный выбор. Попробуйте снова.");
                continue;
            }

            Object selectedInstance = instances.get(classChoice - 1);
            Class<?> selectedClass = selectedInstance.getClass();

            // Поиск методов выбранного класса, отмеченных аннотацией @Callable
            List<Method> callableMethods = new ArrayList<>();
            for (Method method : selectedClass.getDeclaredMethods()) {
                if (method.isAnnotationPresent(Callable.class)) {
                    callableMethods.add(method);
                }
            }

            if (callableMethods.isEmpty()) {
                System.out.println("У данного компонента нет доступных методов для вызова.");
                continue;
            }

            // Подменю выбора метода
            while (true) {
                System.out.println("\n--- Доступные методы для [" + selectedClass.getSimpleName() + "] ---");
                for (int i = 0; i < callableMethods.size(); i++) {
                    Method m = callableMethods.get(i);
                    Callable callableAnnotation = m.getAnnotation(Callable.class);
                    String description = callableAnnotation.value().isEmpty()
                            ? m.getName()
                            : callableAnnotation.value();
                    System.out.printf("%d. %s [%s()]%n", i + 1, description, m.getName());
                }
                System.out.println("0. Назад к выбору компонента");
                System.out.print("Выберите метод для вызова: ");

                int methodChoice = parseInput(scanner);
                if (methodChoice == 0) {
                    break;
                }

                if (methodChoice < 1 || methodChoice > callableMethods.size()) {
                    System.out.println("Неверный выбор метода.");
                    continue;
                }

                Method selectedMethod = callableMethods.get(methodChoice - 1);

                // Вызов метода через Reflection API
                try {
                    selectedMethod.setAccessible(true); // Разрешаем доступ, если метод не public
                    System.out.println("\n[РЕФЛЕКСИЯ] Вызов метода: " + selectedMethod.getName() + "()");
                    selectedMethod.invoke(selectedInstance); // Вызов на созданном ранее экземпляре
                } catch (Exception e) {
                    System.err.println("Ошибка при вызове метода: " + e.getMessage());
                }
            }
        }
    }

    private static int parseInput(Scanner scanner) {
        try {
            return Integer.parseInt(scanner.nextLine().trim());
        } catch (NumberFormatException e) {
            return -1;
        }
    }
}