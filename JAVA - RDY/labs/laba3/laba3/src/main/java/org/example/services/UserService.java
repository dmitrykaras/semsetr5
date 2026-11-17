package org.example.services;

import org.example.annotations.Callable;
import org.example.annotations.Component;

@Component("Сервис управления пользователями")
public class UserService {

    @Callable("Приветствие пользователя")
    public void greetUser() {
        System.out.println("-> [UserService] Привет! Добро пожаловать в систему.");
    }

    @Callable("Вывод списка активных пользователей")
    public void listUsers() {
        System.out.println("-> [UserService] Список пользователей: Admin, Student, Guest");
    }

    // Обычный метод без аннотации @Callable — вызывать через консоль не будем
    public void internalHelper() {
        System.out.println("Внутренний метод");
    }
}