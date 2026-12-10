using System;

namespace TerrainLab.Core.Generators
{
    /// <summary> Алгоритм «ромб — квадрат» (diamond-square,
    /// midpoint displacement). Строит фрактальную поверхность за
    /// log2(N) проходов, на каждом из которых к сетке добавляются
    /// новые узлы со случайным смещением. </summary>
    public sealed class DiamondSquareGenerator : ITerrainGenerator
    {
        public string Name => "Diamond-Square";

        public string Description =>
            "Алгоритм ромба-квадрата: карта делится пополам, " +
            "в центры вписываются случайные высоты, амплитуда " +
            "смещения падает шаг за шагом. Даёт выраженную " +
            "фрактальную структуру и требует сетки (2^k + 1).";

        public HeightField Generate(TerrainParameters parameters,
                                    Rng rng)
        {
            var p = parameters.Sanitized();

            // Алгоритм определён только на сетке (2^k + 1), поэтому
            // берём ближайший подходящий размер, а результат затем
            // пересэмплируем на нужные W x H.
            int size = 2;
            while (size < Math.Max(p.Width, p.Height)) size <<= 1;
            size += 1;

            var grid = new float[size, size];

            // Начальные углы — случайные значения, как это принято
            // в классической схеме.
            grid[0, 0] = rng.NextFloat();
            grid[size - 1, 0] = rng.NextFloat();
            grid[0, size - 1] = rng.NextFloat();
            grid[size - 1, size - 1] = rng.NextFloat();

            float scale = 1f;
            int step = size - 1;

            while (step > 1)
            {
                int half = step / 2;

                // Шаг «ромб»: центр каждого квадрата получает
                // среднее четырёх углов плюс случайное смещение.
                for (int y = half; y < size; y += step)
                {
                    for (int x = half; x < size; x += step)
                    {
                        float sum = grid[x - half, y - half]
                                  + grid[x + half, y - half]
                                  + grid[x - half, y + half]
                                  + grid[x + half, y + half];

                        grid[x, y] = sum * 0.25f
                                     + NextDisplacement(rng, scale);
                    }
                }

                // Шаг «квадрат»: центры сторон получают среднее
                // имеющихся соседей.
                for (int y = 0; y < size; y += half)
                {
                    for (int x = (y + half) % step; x < size;
                         x += step)
                    {
                        float sum = 0f;
                        int count = 0;

                        if (y - half >= 0)
                        {
                            sum += grid[x, y - half];
                            count++;
                        }

                        if (y + half < size)
                        {
                            sum += grid[x, y + half];
                            count++;
                        }

                        if (x - half >= 0)
                        {
                            sum += grid[x - half, y];
                            count++;
                        }

                        if (x + half < size)
                        {
                            sum += grid[x + half, y];
                            count++;
                        }

                        grid[x, y] = sum / count
                                     + NextDisplacement(rng, scale);
                    }
                }

                step = half;

                // Амплитуда смещения падает по мере роста
                // детализации; коэффициент шероховатости управляет
                // изрезанностью.
                scale *= p.DiamondRoughness;
            }

            var raw = new HeightField(size, size);
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                    raw[x, y] = grid[x, y];
            }

            var field = raw.Resample(p.Width, p.Height);
            TerrainPostProcess.Apply(field, p);

            return field;
        }

        /// <summary>Случайное смещение с текущей
        /// амплитудой.</summary>
        private static float NextDisplacement(Rng rng, float scale)
        {
            return (rng.NextFloat() * 2f - 1f) * scale;
        }
    }
}
