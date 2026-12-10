using System;
using System.Collections.Generic;
using System.Diagnostics;

namespace TerrainLab.Core
{
    /// <summary>Результат замера одного алгоритма на одном размере карты.</summary>
    public sealed record BenchmarkResult(
        string Method,
        int MapSize,
        int Repetitions,
        double MeanMs,
        double MedianMs,
        double MinMs,
        double StdMs)
    {
        public override string ToString() =>
            $"{Method,-28} {MapSize,5} {MeanMs,9:F1} {MedianMs,9:F1} {MinMs,9:F1} {StdMs,7:F2}";
    }

    /// <summary>
    /// Стенд для измерения времени генерации. Перед серией замеров выполняется
    /// прогрев (JIT-компиляция и заполнение кэшей), затем несколько повторов,
    /// по которым считаются среднее, медиана, минимум и стандартное отклонение.
    /// </summary>
    public static class TerrainBenchmark
    {
        /// <summary>Замер одного генератора на одном размере карты.</summary>
        public static BenchmarkResult Measure(ITerrainGenerator generator, TerrainParameters baseParameters,
                                              int size, int repetitions, int seed)
        {
            var p = baseParameters.Clone();
            p.Width = size;
            p.Height = size;

            // Прогрев: результат отбрасывается, но код успевает скомпилироваться.
            generator.Generate(p, new Rng(seed));

            var times = new double[repetitions];
            var sw = new Stopwatch();

            for (int i = 0; i < repetitions; i++)
            {
                sw.Restart();
                generator.Generate(p, new Rng(seed + i));
                sw.Stop();
                times[i] = sw.Elapsed.TotalMilliseconds;
            }

            return Summarize(generator.Name, size, times);
        }

        /// <summary>Полная серия замеров: все генераторы на всех размерах.</summary>
        public static List<BenchmarkResult> RunSeries(IEnumerable<ITerrainGenerator> generators,
                                                      TerrainParameters baseParameters,
                                                      int[] sizes,
                                                      int repetitions,
                                                      int seed,
                                                      Action<int, int>? progress = null)
        {
            var genList = new List<ITerrainGenerator>(generators);
            var results = new List<BenchmarkResult>();
            int total = genList.Count * sizes.Length;
            int done = 0;

            foreach (int size in sizes)
            {
                foreach (var gen in genList)
                {
                    results.Add(Measure(gen, baseParameters, size, repetitions, seed));
                    progress?.Invoke(++done, total);
                }
            }

            return results;
        }

        private static BenchmarkResult Summarize(string method, int size, double[] times)
        {
            int n = times.Length;

            double sum = 0;
            foreach (double t in times) sum += t;
            double mean = sum / n;

            double varSum = 0;
            foreach (double t in times) varSum += (t - mean) * (t - mean);

            var sorted = (double[])times.Clone();
            Array.Sort(sorted);

            double median = n % 2 == 1
                ? sorted[n / 2]
                : (sorted[n / 2 - 1] + sorted[n / 2]) * 0.5;

            return new BenchmarkResult(method, size, n, mean, median, sorted[0], Math.Sqrt(varSum / n));
        }
    }
}
