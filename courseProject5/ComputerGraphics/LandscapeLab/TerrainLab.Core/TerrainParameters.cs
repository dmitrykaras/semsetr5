using System;

namespace TerrainLab.Core
{
    /// <summary>Вариант фрактального синтеза на основе шума.</summary>
    public enum NoiseStyle
    {
        /// <summary>Классическое фрактальное броуновское движение (fBm).</summary>
        Fbm = 0,

        /// <summary>«Гребневый» шум (ridged multifractal) — резкие горные хребты.</summary>
        Ridged = 1,

        /// <summary>Billow — «облачный» шум с округлыми формами.</summary>
        Billow = 2
    }

    /// <summary>
    /// Набор входных параметров генерации. Один и тот же набор параметров
    /// при одном и том же seed всегда даёт одну и ту же карту.
    /// </summary>
    public sealed class TerrainParameters
    {
        /// <summary>Зерно генератора: определяет весь случайный ряд.</summary>
        public int Seed { get; set; } = 2026;

        /// <summary>Ширина карты в ячейках.</summary>
        public int Width { get; set; } = 512;

        /// <summary>Высота карты в ячейках.</summary>
        public int Height { get; set; } = 512;

        /// <summary>Число октав (слоёв) фрактального синтеза.</summary>
        public int Octaves { get; set; } = 6;

        /// <summary>Базовая частота: сколько периодов шума укладывается по ширине карты.</summary>
        public float BaseFrequency { get; set; } = 4.0f;

        /// <summary>Лакунарность — во сколько раз растёт частота на каждой октаве.</summary>
        public float Lacunarity { get; set; } = 2.0f;

        /// <summary>Прирост (gain) — во сколько раз падает амплитуда на каждой октаве.</summary>
        public float Gain { get; set; } = 0.5f;

        /// <summary>Тип фрактального синтеза.</summary>
        public NoiseStyle Style { get; set; } = NoiseStyle.Fbm;

        /// <summary>Уровень моря (доля от диапазона высот).</summary>
        public float SeaLevel { get; set; } = 0.22f;

        /// <summary>
        /// Показатель гипсометрической кривой: h' = h^gamma. Значение больше 1
        /// опускает средние высоты и обостряет вершины — получаются равнины
        /// и выраженные горные хребты вместо пологих холмов.
        /// </summary>
        public float HeightCurve { get; set; } = 1.6f;

        /// <summary>Доля воды, которую нужно получить (используется при автоподборе уровня моря).</summary>
        public float TargetWaterShare { get; set; } = 0.30f;

        /// <summary>Размер участка местности в метрах — нужен для расчёта уклонов.</summary>
        public float AreaSizeMeters { get; set; } = 4096f;

        /// <summary>Перепад высот участка в метрах — нужен для расчёта уклонов.</summary>
        public float HeightMeters { get; set; } = 500f;

        /// <summary>Шероховатость diamond-square (0.5 — гладко, 0.7 — сильно изрезано).</summary>
        public float DiamondRoughness { get; set; } = 0.58f;

        /// <summary>Количество капель в гидравлической эрозии.</summary>
        public int ErosionDroplets { get; set; } = 60_000;

        /// <summary>Сила эрозии (доля переносимого материала).</summary>
        public float ErosionStrength { get; set; } = 0.35f;

        /// <summary>Радиус кисти эрозии в ячейках.</summary>
        public int ErosionRadius { get; set; } = 3;

        /// <summary>Доля сглаживания после генерации (0 — без сглаживания).</summary>
        public float Smoothing { get; set; } = 0.0f;

        public TerrainParameters Clone() => (TerrainParameters)MemberwiseClone();

        /// <summary>Копия параметров, приведённая к допустимым диапазонам.</summary>
        public TerrainParameters Sanitized()
        {
            var c = Clone();
            c.Width = Math.Clamp(c.Width, 32, 4096);
            c.Height = Math.Clamp(c.Height, 32, 4096);
            c.Octaves = Math.Clamp(c.Octaves, 1, 12);
            c.BaseFrequency = Math.Clamp(c.BaseFrequency, 0.25f, 32f);
            c.Lacunarity = Math.Clamp(c.Lacunarity, 1.1f, 4f);
            c.Gain = Math.Clamp(c.Gain, 0.1f, 0.9f);
            c.SeaLevel = Math.Clamp(c.SeaLevel, 0.0f, 0.9f);
            c.HeightCurve = Math.Clamp(c.HeightCurve, 0.5f, 3f);
            c.DiamondRoughness = Math.Clamp(c.DiamondRoughness, 0.3f, 0.8f);
            c.ErosionDroplets = Math.Clamp(c.ErosionDroplets, 0, 2_000_000);
            c.ErosionStrength = Math.Clamp(c.ErosionStrength, 0f, 1f);
            c.ErosionRadius = Math.Clamp(c.ErosionRadius, 1, 8);
            c.Smoothing = Math.Clamp(c.Smoothing, 0f, 1f);
            c.AreaSizeMeters = Math.Clamp(c.AreaSizeMeters, 100f, 100_000f);
            c.HeightMeters = Math.Clamp(c.HeightMeters, 10f, 10_000f);
            return c;
        }
    }
}
