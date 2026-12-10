using System;

namespace TerrainLab.Core
{
    /// <summary>
    /// Единая постобработка карты высот, общая для всех генераторов:
    /// нормировка в [0, 1], гипсометрическая кривая и сглаживание.
    /// Благодаря общему шагу результаты алгоритмов сравнимы между собой.
    /// </summary>
    public static class TerrainPostProcess
    {
        public static void Apply(HeightField field, TerrainParameters p)
        {
            // 1. Приведение к диапазону [0, 1] — разные генераторы дают разный размах.
            field.Normalize();

            // 2. Гипсометрическая кривая: перераспределение высот без изменения границ.
            float gamma = p.HeightCurve;
            if (MathF.Abs(gamma - 1f) > 1e-3f)
            {
                var data = field.Raw;
                for (int i = 0; i < data.Length; i++)
                {
                    float v = Math.Clamp(data[i], 0f, 1f);
                    // Pow применяется только к положительным значениям, 0 и 1 остаются на месте.
                    data[i] = MathF.Pow(v, gamma);
                }
            }

            // 3. Необязательное сглаживание — убирает «пиксельность» мелких деталей.
            if (p.Smoothing > 0f)
                field.Smooth(p.Smoothing);
        }
    }
}
