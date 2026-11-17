package org.example.services;

import org.example.annotations.Callable;
import org.example.annotations.Component;

@Component("Сервис отчетов")
public class ReportService {

    @Callable("Сформировать краткий отчет")
    public void generateShortReport() {
        System.out.println("-> [ReportService] Отчет успешно сформирован в " + java.time.LocalTime.now());
    }
}