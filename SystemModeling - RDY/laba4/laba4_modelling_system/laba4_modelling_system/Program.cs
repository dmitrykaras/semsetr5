using System;
using System.Collections.Generic;
using System.Globalization;

namespace H2U1Simulation
{
    // Датчик равномерных чисел xorshift64* (результаты воспроизводимы на любой платформе)
    sealed class Rng
    {
        private ulong _s;

        public Rng(ulong seed)
        {
            ulong x = seed + 0x9E3779B97F4A7C15UL; // инициализация splitmix64
            ulong z = x;
            z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
            z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
            z = z ^ (z >> 31);
            _s = (z == 0UL) ? 1UL : z;
        }

        private ulong NextU64()
        {
            _s ^= _s >> 12;
            _s ^= _s << 25;
            _s ^= _s >> 27;
            return _s * 2685821657736338717UL;
        }

        // Равномерное число на [0,1)
        public double NextDouble()
        {
            return (NextU64() >> 11) * (1.0 / 9007199254740992.0);
        }
    }

    // Распределения
    abstract class Dist
    {
        public double Mean { get; protected set; }
        public double Cv { get; protected set; }
        public abstract double Next(Rng r);

        // Метод обратной функции: X = -ln(1-U)/rate
        protected static double Exp(Rng r, double rate)
        {
            return -Math.Log(1.0 - r.NextDouble()) / rate;
        }
    }

    // M: экспоненциальное распределение
    sealed class ExpDist : Dist
    {
        private readonly double _rate;
        public ExpDist(double mean) { Mean = mean; Cv = 1.0; _rate = 1.0 / mean; }
        public override double Next(Rng r) { return Exp(r, _rate); }
    }

    // H2: гиперэкспоненциальное распределение со сбалансированными средними (p1/l1 = p2/l2)
    sealed class Hyper2Dist : Dist
    {
        private readonly double _p1, _l1, _l2;
        public Hyper2Dist(double mean, double cv)
        {
            Mean = mean; Cv = cv;
            double c2 = cv * cv;
            _p1 = 0.5 * (1.0 + Math.Sqrt((c2 - 1.0) / (c2 + 1.0)));
            _l1 = 2.0 * _p1 / mean;
            _l2 = 2.0 * (1.0 - _p1) / mean;
        }
        public override double Next(Rng r)
        {
            double u = r.NextDouble(); // 1) выбор ветви
            double rate = (u < _p1) ? _l1 : _l2;
            return Exp(r, rate); // 2) экспонента с выбранным параметром
        }
    }

    // U: равномерное распределение на [mean-h; mean+h], cv = h/(mean*sqrt(3)), cv <= 1/sqrt(3)
    sealed class UniformDist : Dist
    {
        private readonly double _a, _b;
        public UniformDist(double mean, double cv)
        {
            Mean = mean; Cv = cv;
            double h = cv * mean * Math.Sqrt(3.0);
            if (h > mean + 1e-12) throw new ArgumentException("Для U допустимо cv <= 1/sqrt(3)");
            _a = mean - h; _b = mean + h;
        }
        public override double Next(Rng r) { return _a + (_b - _a) * r.NextDouble(); }
    }

    // Результаты одного прогона
    sealed class Result
    {
        public double Wq, W, MeanOut, CvOut, Lq, Ploss, Util;
        public double[] ToArray() { return new[] { Wq, W, MeanOut, CvOut, Lq, Ploss, Util }; }
    }

    static class Model
    {
        // GI/G/1/K с событийным продвижением таймера
        public static Result Simulate(Dist arr, Dist svc, int n, int warm, int K, Rng rng)
        {
            double t = 0.0, tPrev = 0.0;
            double nextArr = arr.Next(rng);
            double nextDep = double.PositiveInfinity;
            var queue = new Queue<double>(); // моменты прихода ожидающих заявок
            bool busy = false;
            double curArr = 0.0, curStart = 0.0; // заявка в приборе

            bool rec = (warm == 0); // идёт ли сбор статистики
            double tStart = 0.0, lastDep = -1.0;
            double sumWq = 0, sumW = 0, sumD = 0, sumD2 = 0, areaQ = 0, areaBusy = 0;
            int recServed = 0, cntD = 0, arrivedRec = 0, lostRec = 0, served = 0;

            while (true)
            {
                bool isArrival = nextArr <= nextDep;
                double tn = isArrival ? nextArr : nextDep;
                t = tn;
                if (rec) // интегралы по модельному времени
                {
                    areaQ += queue.Count * (t - tPrev);
                    if (busy) areaBusy += (t - tPrev);
                }
                tPrev = t;

                if (isArrival)
                {
                    if (rec) arrivedRec++;
                    if (!busy)
                    {
                        busy = true; curArr = t; curStart = t;
                        nextDep = t + svc.Next(rng);
                    }
                    else if (K < 0 || queue.Count < K)
                    {
                        queue.Enqueue(t);
                    }
                    else if (rec)
                    {
                        lostRec++; // накопитель заполнен - отказ
                    }
                    nextArr = t + arr.Next(rng);
                }
                else
                {
                    served++;
                    if (rec)
                    {
                        sumWq += curStart - curArr;
                        sumW += t - curArr;
                        recServed++;
                        if (lastDep >= 0.0)
                        {
                            double d = t - lastDep;
                            sumD += d; sumD2 += d * d; cntD++;
                        }
                        lastDep = t;
                    }
                    else if (served == warm) // конец прогрева: обнуляем счётчики
                    {
                        rec = true; tStart = t; lastDep = t;
                    }

                    if (queue.Count > 0)
                    {
                        curArr = queue.Dequeue(); curStart = t;
                        nextDep = t + svc.Next(rng);
                    }
                    else
                    {
                        busy = false; nextDep = double.PositiveInfinity;
                    }
                    if (rec && recServed == n) break;
                }
            }

            double T = t - tStart;
            double mD = sumD / cntD;
            double varD = (sumD2 - cntD * mD * mD) / (cntD - 1);
            var res = new Result();
            res.Wq = sumWq / recServed;
            res.W = sumW / recServed;
            res.MeanOut = mD;
            res.CvOut = Math.Sqrt(varD) / mD;
            res.Lq = areaQ / T;
            res.Util = areaBusy / T;
            res.Ploss = arrivedRec > 0 ? (double)lostRec / arrivedRec : 0.0;
            return res;
        }
    }

    static class Program
    {
        const int Reps = 100; // число независимых прогонов для усреднения
        static readonly string[] Names = { "Wq", "W", "Tвых", "CVвых", "Lq", "Pотк", "Загр" };
        static readonly CultureInfo Ci = CultureInfo.InvariantCulture;

        // Среднее по Reps независимым прогонам и полуширина 95% доверительного интервала
        static void Replicate(Dist a, Dist s, int n, int warm, int K, out double[] mean, out double[] ci)
        {
            var vals = new double[7][];
            for (int j = 0; j < 7; j++) vals[j] = new double[Reps];
            for (int i = 0; i < Reps; i++)
            {
                var r = Model.Simulate(a, s, n, warm, K, new Rng(1000UL + (ulong)i)).ToArray();
                for (int j = 0; j < 7; j++) vals[j][i] = r[j];
            }
            mean = new double[7]; ci = new double[7];
            for (int j = 0; j < 7; j++)
            {
                double m = 0; foreach (double v in vals[j]) m += v; m /= Reps;
                double ss = 0; foreach (double v in vals[j]) ss += (v - m) * (v - m);
                mean[j] = m;
                ci[j] = 1.96 * Math.Sqrt(ss / (Reps - 1)) / Math.Sqrt(Reps);
            }
        }

        static string F(double x) { return x.ToString("F4", Ci); }

        static void PrintRow(string label, double[] v)
        {
            Console.WriteLine("{0,-34} Wq={1} W={2} Tвых={3} CVвых={4} Lq={5} Pотк={6}",
                label, F(v[0]), F(v[1]), F(v[2]), F(v[3]), F(v[4]), F(v[5]));
        }

        static void Main()
        {
            const double mu = 1.0; // mu фиксируем, меняем lambda
            double[] rhos = { 0.1, 0.5, 0.9 };
            double cvU = 1.0 / Math.Sqrt(3.0); // U(0; 2/mu)
            var svcU = new UniformDist(1.0 / mu, cvU);
            var svcM = new ExpDist(1.0 / mu);

            // Проверка на M/M/1 (теория: Wq = rho/(mu-lambda), W = 1/(mu-lambda), Tвых = 1/lambda, CVвых = 1)
            Console.WriteLine("=== 1. Проверка M/M/1 (N=5000, прогрев 300) ===");
            foreach (double rho in rhos)
            {
                double lam = rho * mu;
                var arrM = new ExpDist(1.0 / lam);
                var one = Model.Simulate(arrM, svcM, 5000, 300, -1, new Rng(12345UL)).ToArray();
                double[] m, c; Replicate(arrM, svcM, 5000, 300, -1, out m, out c);
                PrintRow("rho=" + F(rho) + " один прогон", one);
                PrintRow("rho=" + F(rho) + " среднее " + Reps, m);
                Console.WriteLine("   теория: Wq={0} W={1} Tвых={2} CVвых=1 Lq={3}",
                    F(rho / (mu - lam)), F(1.0 / (mu - lam)), F(1.0 / lam), F(rho * rho / (1 - rho)));
            }

            // H2/U/1: число заявок и прогрев
            Console.WriteLine("\n=== 2. H2/U/1, CVвх=2, U(0;2): число заявок и прогрев ===");
            foreach (double rho in rhos)
            {
                var arr = new Hyper2Dist(1.0 / (rho * mu), 2.0);
                foreach (int n in new[] { 1000, 5000 })
                    foreach (int warm in new[] { 0, 300 })
                    {
                        var one = Model.Simulate(arr, svcU, n, warm, -1, new Rng(12345UL)).ToArray();
                        double[] m, c; Replicate(arr, svcU, n, warm, -1, out m, out c);
                        string lb = "rho=" + F(rho) + " N=" + n + " прогрев=" + warm;
                        PrintRow(lb + " (1 прогон)", one);
                        PrintRow(lb + " (среднее)", m);
                    }
                double kingman = rho / (1 - rho) * (4.0 + cvU * cvU) / 2.0 / mu;
                Console.WriteLine("   Кингман: Wq~{0}", F(kingman));
            }

            // Влияние CV входного потока (U(0;2) фиксировано; CV=1 даёт M/U/1 - точная формула П-Х)
            Console.WriteLine("\n=== 3. Влияние CV входного потока (N=5000, прогрев 300) ===");
            foreach (double rho in rhos)
                foreach (double cva in new[] { 1.0, 1.5, 2.0, 3.0, 4.0 })
                {
                    var arr = new Hyper2Dist(1.0 / (rho * mu), cva);
                    double[] m, c; Replicate(arr, svcU, 5000, 300, -1, out m, out c);
                    PrintRow("rho=" + F(rho) + " CVвх=" + F(cva), m);
                }

            // Влияние CV обслуживания (CVвх=2): D (0), U(0.5;1.5) (0.289), U(0;2) (0.577)
            Console.WriteLine("\n=== 4. Влияние CV обслуживания (CVвх=2) ===");
            foreach (double rho in rhos)
                foreach (double cvs in new[] { 0.0, 0.5 / Math.Sqrt(3.0), cvU })
                {
                    var arr = new Hyper2Dist(1.0 / (rho * mu), 2.0);
                    var svc = new UniformDist(1.0 / mu, cvs);
                    double[] m, c; Replicate(arr, svc, 5000, 300, -1, out m, out c);
                    PrintRow("rho=" + F(rho) + " CVобсл=" + F(cvs), m);
                }

            // Ограниченный накопитель K = 2, 5, 10
            Console.WriteLine("\n=== 5. H2/U/1/K (CVвх=2, U(0;2)), N=5000, прогрев 300 ===");
            foreach (double rho in new[] { 0.1, 0.5, 0.9, 1.2 })
                foreach (int K in new[] { 2, 5, 10, -1 })
                {
                    var arr = new Hyper2Dist(1.0 / (rho * mu), 2.0);
                    double[] m, c; Replicate(arr, svcU, 5000, 300, K, out m, out c);
                    PrintRow("rho=" + F(rho) + " K=" + (K < 0 ? "inf" : K.ToString()), m);
                }

            // Длинный справочный прогон (1 000 000 заявок, прогрев 10 000)
            Console.WriteLine("\n=== 7. Длинный прогон: 1 000 000 заявок ===");
            foreach (double rho in rhos)
            {
                var lm = Model.Simulate(new ExpDist(1.0 / (rho * mu)), svcM, 1000000, 10000, -1, new Rng(777UL)).ToArray();
                PrintRow("M/M/1 rho=" + F(rho), lm);
                var lh = Model.Simulate(new Hyper2Dist(1.0 / (rho * mu), 2.0), svcU, 1000000, 10000, -1, new Rng(777UL)).ToArray();
                PrintRow("H2/U/1 rho=" + F(rho), lh);
            }

            // Проверка M/M/1/K: Pотк = (1-rho) rho^N/(1-rho^(N+1)), N=K+1 - ёмкость системы
            Console.WriteLine("\n=== 6. Проверка M/M/1/K ===");
            foreach (double rho in new[] { 0.5, 0.9, 1.2 })
                foreach (int K in new[] { 2, 5, 10 })
                {
                    var arrM = new ExpDist(1.0 / (rho * mu));
                    double[] m, c; Replicate(arrM, svcM, 5000, 300, K, out m, out c);
                    int N = K + 1;
                    double pth = (Math.Abs(rho - 1) < 1e-12) ? 1.0 / (N + 1)
                        : (1 - rho) * Math.Pow(rho, N) / (1 - Math.Pow(rho, N + 1));
                    Console.WriteLine("rho={0} K={1}: Pотк(мод)={2} Pотк(теор)={3}", F(rho), K, F(m[5]), F(pth));
                }
        }
    }
}