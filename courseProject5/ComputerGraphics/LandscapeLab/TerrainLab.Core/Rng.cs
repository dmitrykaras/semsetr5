using System;

namespace TerrainLab.Core
{
    /// <summary>
    /// Детерминированный генератор псевдослучайных чисел (ГПСЧ) на основе PCG32.
    /// Собственная реализация выбрана сознательно: последовательность System.Random
    /// не гарантируется неизменной между версиями .NET, а для воспроизводимости
    /// карт по seed нужен стабильный алгоритм.
    /// </summary>
    public sealed class Rng
    {
        private const ulong Multiplier = 6364136223846793005UL;

        private ulong _state;
        private readonly ulong _increment;

        public Rng(int seed)
        {
            _state = 0UL;
            _increment = ((ulong)(uint)seed << 1) | 1UL;
            NextUInt();
            _state += (ulong)(uint)seed ^ 0x9E3779B97F4A7C15UL;
            NextUInt();
        }

        /// <summary>Следующее 32-битное беззнаковое число (алгоритм PCG-XSH-RR).</summary>
        public uint NextUInt()
        {
            ulong old = _state;
            _state = old * Multiplier + _increment;
            uint xorshifted = (uint)(((old >> 18) ^ old) >> 27);
            int rot = (int)(old >> 59);
            return (xorshifted >> rot) | (xorshifted << ((-rot) & 31));
        }

        /// <summary>Случайное число в диапазоне [0, 1) с 24 битами мантиссы.</summary>
        public float NextFloat() => (NextUInt() >> 8) * (1.0f / 16777216.0f);

        /// <summary>Случайное число в диапазоне [min, max).</summary>
        public float NextFloat(float min, float max) => min + (max - min) * NextFloat();

        /// <summary>Целое число в диапазоне [0, max).</summary>
        public int NextInt(int max)
        {
            if (max <= 0) throw new ArgumentOutOfRangeException(nameof(max));
            return (int)(NextUInt() % (uint)max);
        }

        /// <summary>Нормально распределённое число (преобразование Бокса — Мюллера).</summary>
        public float NextGaussian()
        {
            float u1 = Math.Max(NextFloat(), 1e-7f);
            float u2 = NextFloat();
            return MathF.Sqrt(-2f * MathF.Log(u1)) * MathF.Cos(2f * MathF.PI * u2);
        }

        /// <summary>Перемешивание массива (Фишер — Йетс).</summary>
        public void Shuffle(int[] values)
        {
            for (int i = values.Length - 1; i > 0; i--)
            {
                int j = NextInt(i + 1);
                (values[i], values[j]) = (values[j], values[i]);
            }
        }
    }
}
