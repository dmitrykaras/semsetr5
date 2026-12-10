using System;

namespace TerrainLab.Core
{
    /// <summary>Параметры построения растрового изображения рельефа.</summary>
    public sealed class TerrainRenderOptions
    {
        /// <summary>Раскрашивать по высоте (иначе — оттенки серого).</summary>
        public bool Colorize { get; set; } = true;

        /// <summary>Учитывать освещение (hillshading).</summary>
        public bool Shade { get; set; } = true;

        /// <summary>Показывать воду ниже уровня моря.</summary>
        public bool ShowWater { get; set; } = true;

        /// <summary>
        /// Коэффициент усиления наклона при расчёте нормалей. Уклон считается
        /// в метрах (через размер участка и перепад высот), поэтому вид рельефа
        /// почти не зависит от разрешения карты.
        /// </summary>
        public float SlopeScale { get; set; } = 0.5f;

        /// <summary>Азимут источника света в градусах (по часовой стрелке от севера).</summary>
        public float LightAzimuth { get; set; } = 315f;

        /// <summary>Высота источника света над горизонтом в градусах.</summary>
        public float LightAltitude { get; set; } = 45f;

        /// <summary>Снеговая линия (доля от диапазона высот).</summary>
        public float SnowLine { get; set; } = 0.78f;
    }

    /// <summary>
    /// Растеризация карты высот: гипсометрическая раскраска, вода и затенение.
    /// Возвращает массив пикселей BGRA32, который может быть упакован в BitmapSource
    /// (WPF) или сохранён в PNG.
    /// </summary>
    public static class TerrainRenderer
    {
        /// <summary>Построение цветного изображения рельефа.</summary>
        public static byte[] Render(HeightField field, TerrainParameters p, TerrainRenderOptions opt)
        {
            int w = field.Width;
            int h = field.Height;
            var pixels = new byte[w * h * 4];

            // Вектор света в левой системе координат (y направлен вниз по карте).
            float az = opt.LightAzimuth * MathF.PI / 180f;
            float alt = opt.LightAltitude * MathF.PI / 180f;
            float lx = MathF.Cos(alt) * MathF.Sin(az);
            float ly = MathF.Cos(alt) * MathF.Cos(az);
            float lz = MathF.Sin(alt);

            float sea = p.SeaLevel;
            float invLand = 1f / MathF.Max(1e-4f, 1f - sea);

            // Пересчёт нормализованной высоты в метры на один шаг сетки: именно
            // такая величина даёт физически осмысленный угол наклона.
            float cellMeters = p.AreaSizeMeters / Math.Max(1, w - 1);
            float verticalScale = p.HeightMeters / MathF.Max(1e-3f, cellMeters) * opt.SlopeScale;

            for (int y = 0; y < h; y++)
            {
                int ym = Math.Max(y - 1, 0);
                int yp = Math.Min(y + 1, h - 1);

                for (int x = 0; x < w; x++)
                {
                    int xm = Math.Max(x - 1, 0);
                    int xp = Math.Min(x + 1, w - 1);

                    float height = field[x, y];
                    bool isWater = height < sea && opt.ShowWater;

                    // Нормаль по центральным разностям; масштаб по вертикали задаётся усилением.
                    float dzdx = (field[xp, y] - field[xm, y]) * 0.5f * verticalScale;
                    float dzdy = (field[x, yp] - field[x, ym]) * 0.5f * verticalScale;
                    float nx = -dzdx;
                    float ny = -dzdy;
                    float nz = 1f;
                    float nlen = MathF.Sqrt(nx * nx + ny * ny + nz * nz);
                    nx /= nlen; ny /= nlen; nz /= nlen;

                    // Уклон в градусах — нужен для выбора «скалистых» участков.
                    float slopeDeg = MathF.Acos(Math.Clamp(nz, -1f, 1f)) * 180f / MathF.PI;

                    float r, g, b;

                    if (isWater)
                    {
                        // Поверхность воды горизонтальна: нормаль строго вертикальная,
                        // поэтому затенения от рельефа дна на ней нет.
                        nx = 0f; ny = 0f; nz = 1f;
                        slopeDeg = 0f;

                        // Глубина воды: чем ниже дно, тем темнее и синее оттенок.
                        float depth = Math.Clamp((sea - height) / MathF.Max(1e-4f, sea), 0f, 1f);
                        r = 0.06f + 0.20f * (1f - depth);
                        g = 0.20f + 0.32f * (1f - depth);
                        b = 0.34f + 0.36f * (1f - depth);
                    }
                    else if (opt.Colorize)
                    {
                        // Высота над уровнем моря, нормированная на диапазон суши.
                        float a = Math.Clamp((height - sea) * invLand, 0f, 1f);
                        Palette(a, slopeDeg, opt.SnowLine, out r, out g, out b);
                    }
                    else
                    {
                        float gray = Math.Clamp(height, 0f, 1f);
                        r = g = b = gray;
                    }

                    if (opt.Shade)
                    {
                        // Модель Ламберта с постоянной подсветкой: I = ambient + diffuse * (N · L).
                        float diffuse = MathF.Max(0f, nx * lx + ny * ly + nz * lz);
                        float light = 0.42f + 0.78f * diffuse;
                        light = Math.Clamp(light, 0.35f, 1.25f);
                        r *= light; g *= light; b *= light;
                    }

                    int idx = (y * w + x) * 4;
                    pixels[idx + 0] = ToByte(b);
                    pixels[idx + 1] = ToByte(g);
                    pixels[idx + 2] = ToByte(r);
                    pixels[idx + 3] = 255;
                }
            }

            return pixels;
        }

        /// <summary>Оттенки серого строго по высоте (для иллюстрации «сырой» карты высот).</summary>
        public static byte[] RenderGrayscale(HeightField field)
        {
            int w = field.Width;
            int h = field.Height;
            var pixels = new byte[w * h * 4];

            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    byte v = ToByte(field[x, y]);
                    int idx = (y * w + x) * 4;
                    pixels[idx + 0] = v;
                    pixels[idx + 1] = v;
                    pixels[idx + 2] = v;
                    pixels[idx + 3] = 255;
                }
            }

            return pixels;
        }

        /// <summary>
        /// Гипсометрическая палитра: песок у воды, луга, лес, скалы, снег.
        /// Крутые склоны сдвигаются к каменистому оттенку.
        /// </summary>
        private static void Palette(float a, float slopeDeg, float snowLine,
                                    out float r, out float g, out float b)
        {
            // Опорные точки палитры: (доля высоты, R, G, B).
            ReadOnlySpan<(float T, float R, float G, float B)> stops = stackalloc (float, float, float, float)[]
            {
                (0.00f, 0.86f, 0.81f, 0.63f),   // песчаный берег
                (0.03f, 0.70f, 0.73f, 0.49f),   // сухие луга
                (0.12f, 0.52f, 0.64f, 0.36f),   // луга
                (0.32f, 0.34f, 0.50f, 0.27f),   // лес
                (0.55f, 0.30f, 0.43f, 0.26f),   // тёмный хвойный лес
                (0.70f, 0.45f, 0.43f, 0.36f),   // каменистые склоны
                (0.84f, 0.62f, 0.61f, 0.58f),   // серые скалы
                (1.00f, 0.98f, 0.98f, 1.00f)    // снег
            };

            float t = Math.Clamp(a, 0f, 1f);
            r = stops[^1].R; g = stops[^1].G; b = stops[^1].B;

            for (int i = 0; i < stops.Length - 1; i++)
            {
                var s0 = stops[i];
                var s1 = stops[i + 1];
                if (t >= s0.T && t <= s1.T)
                {
                    float k = (t - s0.T) / MathF.Max(1e-5f, s1.T - s0.T);
                    r = s0.R + (s1.R - s0.R) * k;
                    g = s0.G + (s1.G - s0.G) * k;
                    b = s0.B + (s1.B - s0.B) * k;
                    break;
                }
            }

            // Крутизна: на склонах круче 33° трава уступает место камню.
            if (slopeDeg > 33f)
            {
                float rock = Math.Clamp((slopeDeg - 33f) / 22f, 0f, 1f) * 0.55f;
                r = r * (1f - rock) + 0.44f * rock;
                g = g * (1f - rock) + 0.42f * rock;
                b = b * (1f - rock) + 0.38f * rock;
            }

            // Снеговая линия: выше неё цвет плавно уходит в белый.
            float snowStart = Math.Clamp(snowLine, 0.3f, 0.99f);
            if (a > snowStart)
            {
                float k = Math.Clamp((a - snowStart) / MathF.Max(1e-4f, 1f - snowStart), 0f, 1f);
                k = k * k;
                r = r * (1f - k) + 0.97f * k;
                g = g * (1f - k) + 0.97f * k;
                b = b * (1f - k) + 0.99f * k;
            }
        }

        private static byte ToByte(float v) => (byte)Math.Clamp((int)(v * 255f + 0.5f), 0, 255);
    }
}
