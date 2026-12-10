using System;

namespace TerrainLab.Core
{
    /// <summary> Улучшенный шум Перлина (Ken Perlin, 2002) для
    /// двумерного случая. Таблица перестановок строится из seed,
    /// поэтому шум полностью воспроизводим. </summary>
    public sealed class PerlinNoise
    {
        private readonly int[] _perm = new int[512];

        public PerlinNoise(Rng rng)
        {
            var p = new int[256];
            for (int i = 0; i < 256; i++) p[i] = i;
            rng.Shuffle(p);

            // Таблица дублируется, чтобы не брать остаток при
            // каждом обращении к ней.
            for (int i = 0; i < 512; i++) _perm[i] = p[i & 255];
        }

        /// <summary> Одна октава шума; результат примерно в
        /// диапазоне [-1, 1]. </summary>
        public float Noise(float x, float y)
        {
            int xi = (int)MathF.Floor(x);
            int yi = (int)MathF.Floor(y);

            float xf = x - xi;
            float yf = y - yi;

            int x0 = xi & 255;
            int y0 = yi & 255;

            float u = Fade(xf);
            float v = Fade(yf);

            int aa = _perm[_perm[x0] + y0];
            int ab = _perm[_perm[x0] + y0 + 1];
            int ba = _perm[_perm[x0 + 1] + y0];
            int bb = _perm[_perm[x0 + 1] + y0 + 1];

            float x1 = Lerp(Grad(aa, xf, yf),
                            Grad(ba, xf - 1f, yf), u);
            float x2 = Lerp(Grad(ab, xf, yf - 1f),
                            Grad(bb, xf - 1f, yf - 1f), u);

            // Масштаб 1.4 подобран так, чтобы результат заполнял
            // диапазон [-1, 1].
            return Lerp(x1, x2, v) * 1.4f;
        }

        /// <summary> Фрактальный синтез: суммирование октав шума с
        /// нарастающей частотой и убывающей амплитудой. Возвращает
        /// значение примерно в диапазоне [-1, 1]. </summary>
        public float Fbm(float x, float y, int octaves,
                         float lacunarity,
                         float gain, NoiseStyle style)
        {
            float amplitude = 1f;
            float frequency = 1f;
            float sum = 0f;
            float norm = 0f;

            // Для гребневого шума используется накопление по «весу»
            // предыдущей октавы.
            float weight = 1f;

            for (int o = 0; o < octaves; o++)
            {
                float n = Noise(x * frequency, y * frequency);

                switch (style)
                {
                    case NoiseStyle.Ridged:
                        n = 1f - MathF.Abs(n);
                        n *= n;
                        n *= weight;
                        weight = Math.Clamp(n * 2f, 0f, 1f);
                        break;

                    case NoiseStyle.Billow:
                        n = MathF.Abs(n) * 2f - 1f;
                        break;
                }

                sum += n * amplitude;
                norm += amplitude;

                frequency *= lacunarity;
                amplitude *= gain;
            }

            return norm > 0f ? sum / norm : 0f;
        }

        /// <summary>Сглаживающая функция 6t^5 - 15t^4 +
        /// 10t^3.</summary>
        private static float Fade(float t)
        {
            return t * t * t * (t * (t * 6f - 15f) + 10f);
        }

        private static float Lerp(float a, float b, float t)
        {
            return a + (b - a) * t;
        }

        /// <summary> Восемь направлений градиента (достаточно для
        /// 2D и быстрее полной таблицы). </summary>
        private static float Grad(int hash, float x, float y)
        {
            switch (hash & 7)
            {
                case 0: return x + y;
                case 1: return -x + y;
                case 2: return x - y;
                case 3: return -x - y;
                case 4: return x;
                case 5: return -x;
                case 6: return y;
                default: return -y;
            }
        }
    }
}
