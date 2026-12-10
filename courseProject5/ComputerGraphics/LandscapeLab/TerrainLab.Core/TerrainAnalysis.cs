using System;
using System.Collections.Generic;

namespace TerrainLab.Core
{
    /// <summary>
    /// Количественные характеристики карты высот. Используются и в интерфейсе,
    /// и при сравнении алгоритмов в главе о производительности и качестве.
    /// </summary>
    public sealed record TerrainStatistics(
        float MinHeight,
        float MaxHeight,
        float MeanHeight,
        float StdHeight,
        float WaterShare,
        float LandShare,
        float MeanSlopeDegrees,
        float MaxSlopeDegrees,
        float RoughnessMeters,
        int PeakCount)
    {
        /// <summary>Доля площади выше снеговой линии (для оценки «альпийских» зон).</summary>
        public float SnowShare { get; init; }

        /// <summary>
        /// Расчёт характеристик карты. Уклоны и шероховатость пересчитываются
        /// в метры через размер участка и перепад высот.
        /// </summary>
        public static TerrainStatistics Analyze(HeightField field, TerrainParameters p)
        {
            int w = field.Width;
            int h = field.Height;

            float min = float.MaxValue, max = float.MinValue;
            double sum = 0, sumSq = 0;
            int water = 0;

            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    float v = field[x, y];
                    if (v < min) min = v;
                    if (v > max) max = v;
                    sum += v;
                    sumSq += v * (double)v;
                    if (v < p.SeaLevel) water++;
                }
            }

            int total = w * h;
            double mean = sum / total;
            float std = (float)Math.Sqrt(Math.Max(0, sumSq / total - mean * mean));

            // Шаг сетки в метрах по горизонтали и масштаб перевода высоты в метры.
            float cellMeters = p.AreaSizeMeters / Math.Max(1, w - 1);
            float heightScale = p.HeightMeters;

            double slopeSum = 0;
            float maxSlope = 0;
            double roughSum = 0;
            int roughCount = 0;

            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    int xm = Math.Max(x - 1, 0);
                    int xp = Math.Min(x + 1, w - 1);
                    int ym = Math.Max(y - 1, 0);
                    int yp = Math.Min(y + 1, h - 1);

                    float dzdx = (field[xp, y] - field[xm, y]) * heightScale / (2f * cellMeters);
                    float dzdy = (field[x, yp] - field[x, ym]) * heightScale / (2f * cellMeters);

                    float slope = MathF.Atan(MathF.Sqrt(dzdx * dzdx + dzdy * dzdy)) * 180f / MathF.PI;
                    slopeSum += slope;
                    if (slope > maxSlope) maxSlope = slope;

                    // Шероховатость — средний модуль дискретного лапласиана (в метрах).
                    float lap = 4f * field[x, y]
                              - field[xm, y] - field[xp, y] - field[x, ym] - field[x, yp];
                    roughSum += Math.Abs(lap) * heightScale;
                    roughCount++;
                }
            }

            // Подсчёт вершин: локальные максимумы в окне 5x5, заметно выделяющиеся
            // над уровнем моря. Окно шире 3x3 отсекает мелкие неровности шума.
            int peaks = 0;
            for (int y = 2; y < h - 2; y++)
            {
                for (int x = 2; x < w - 2; x++)
                {
                    float v = field[x, y];
                    if (v <= p.SeaLevel + 0.12f) continue;

                    bool isPeak = true;
                    for (int dy = -2; dy <= 2 && isPeak; dy++)
                        for (int dx = -2; dx <= 2; dx++)
                        {
                            if (dx == 0 && dy == 0) continue;
                            if (field[x + dx, y + dy] >= v) { isPeak = false; break; }
                        }

                    if (isPeak) peaks++;
                }
            }

            float snowShare = ShareAbove(field, 0.78f);

            return new TerrainStatistics(
                MinHeight: min,
                MaxHeight: max,
                MeanHeight: (float)mean,
                StdHeight: std,
                WaterShare: (float)water / total,
                LandShare: 1f - (float)water / total,
                MeanSlopeDegrees: (float)(slopeSum / total),
                MaxSlopeDegrees: maxSlope,
                RoughnessMeters: (float)(roughSum / Math.Max(1, roughCount)),
                PeakCount: peaks)
            {
                SnowShare = snowShare
            };
        }

        /// <summary>Доля ячеек выше заданного уровня.</summary>
        public static float ShareAbove(HeightField field, float level)
        {
            int count = 0;
            foreach (float v in field.Raw)
                if (v >= level) count++;
            return (float)count / field.Raw.Length;
        }

        /// <summary>
        /// Подбор уровня моря под заданную долю воды: берётся квантиль распределения высот.
        /// Позволяет задавать «сколько процентов карты занимает вода» вместо абсолютного уровня.
        /// </summary>
        public static float SeaLevelForWaterShare(HeightField field, float share)
        {
            share = Math.Clamp(share, 0f, 0.95f);
            var values = (float[])field.Raw.Clone();
            Array.Sort(values);

            int index = (int)(share * (values.Length - 1));
            return values[index];
        }

        /// <summary>Гистограмма распределения высот (64 интервала).</summary>
        public static int[] Histogram(HeightField field, int bins = 64)
        {
            var hist = new int[bins];
            foreach (float v in field.Raw)
            {
                int b = (int)(Math.Clamp(v, 0f, 0.9999f) * bins);
                hist[b]++;
            }
            return hist;
        }
    }
}
