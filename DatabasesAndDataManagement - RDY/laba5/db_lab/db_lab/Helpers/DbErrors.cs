using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace RailwayBooking.Helpers;

/// <summary>
/// Преобразует ошибки PostgreSQL (SQLSTATE) в понятные пользователю сообщения.
/// </summary>
public static class DbErrors
{
    public static string Describe(DbUpdateException ex)
    {
        return (ex.InnerException as PostgresException)?.SqlState switch
        {
            "23505" => "Нарушена уникальность: такая запись (или такое значение) уже существует.",
            "23503" => "Операция невозможна: запись связана с другими данными (рейсами или билетами).",
            "23514" => "Данные нарушают ограничение БД (например, время прибытия раньше отправления или цена ≤ 0).",
            "22001" => "Одно из значений слишком длинное для поля в базе данных.",
            "23502" => "Не заполнено обязательное поле.",
            _ => "Не удалось сохранить изменения в базе данных."
        };
    }
}
