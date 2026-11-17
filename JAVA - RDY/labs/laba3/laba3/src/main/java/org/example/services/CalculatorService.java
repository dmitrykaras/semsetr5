package org.example.services;

import org.example.annotations.Callable;
import org.example.annotations.Component;

@Component("Сервис калькулятора")
public class CalculatorService {

    @Callable("Выполнить тестовое сложение (2 + 3)")
    public void addNumbers() {
        int a = 2;
        int b = 3;
        System.out.println("-> [CalculatorService] Результат 2 + 3 = " + (a + b));
    }

    @Callable("Генерация случайного числа")
    public void generateRandomNumber() {
        int random = (int) (Math.random() * 100);
        System.out.println("-> [CalculatorService] Сгенерированное число: " + random);
    }
}