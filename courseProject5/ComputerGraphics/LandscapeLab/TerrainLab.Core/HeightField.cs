using System;

namespace TerrainLab.Core
{
    /// <summary>
    /// Карта высот (height field) — равномерная сетка значений высоты в диапазоне [0, 1].
    /// Хранится в одномерном массиве <see cref="_data"/> построчно: index = y * Width + x.
    /// </summary>
    public sealed class HeightField
    {
        private readonly float[] _data;

        public int Width { get; }
        public int Height { get; }

        public HeightField(int width, int height)
        {
            if (width < 2 || height < 2)
                throw new ArgumentOutOfRangeException(nameof(width), "Размер карты должен быть не менее 2x2.");

            Width = width;
            Height = height;
            _data = new float[width * height];
        }

        public float[] Raw => _data;

        /// <summary>Доступ к ячейке по индексам сетки.</summary>
        public float this[int x, int y]
        {
            get => _data[y * Width + x];
            set => _data[y * Width + x] = value;
        }

        /// <summary>Минимальное и максимальное значения высоты в поле.</summary>
        public (float Min, float Max) Range()
        {
            float min = float.MaxValue;
            float max = float.MinValue;
            foreach (float v in _data)
            {
                if (v < min) min = v;
                if (v > max) max = v;
            }
            return (min, max);
        }

        /// <summary>Среднее значение высоты.</summary>
        public float Mean()
        {
            double sum = 0.0;
            foreach (float v in _data) sum += v;
            return (float)(sum / _data.Length);
        }

        /// <summary>
        /// Приводит все значения к диапазону [0, 1]. Используется после генераторов,
        /// которые работают в произвольном диапазоне (diamond-square, эрозия).
        /// </summary>
        public void Normalize()
        {
            var (min, max) = Range();
            float span = max - min;
            if (span <= 1e-9f)
            {
                Array.Clear(_data, 0, _data.Length);
                return;
            }

            float inv = 1.0f / span;
            for (int i = 0; i < _data.Length; i++)
                _data[i] = (_data[i] - min) * inv;
        }

        public HeightField Clone()
        {
            var copy = new HeightField(Width, Height);
            Array.Copy(_data, copy._data, _data.Length);
            return copy;
        }

        /// <summary>
        /// Билинейная выборка в нормализованных координатах [0, 1] x [0, 1].
        /// Нужна для пересэмплирования карт на другой размер сетки.
        /// </summary>
        public float SampleNormalized(float u, float v)
        {
            float fx = u * (Width - 1);
            float fy = v * (Height - 1);
            return SampleBilinear(fx, fy);
        }

        /// <summary>Билинейная выборка по «пиксельным» координатам с ограничением по краям.</summary>
        public float SampleBilinear(float fx, float fy)
        {
            int x0 = (int)MathF.Floor(fx);
            int y0 = (int)MathF.Floor(fy);
            float tx = fx - x0;
            float ty = fy - y0;

            float h00 = this[Clamp(x0, 0, Width - 1), Clamp(y0, 0, Height - 1)];
            float h10 = this[Clamp(x0 + 1, 0, Width - 1), Clamp(y0, 0, Height - 1)];
            float h01 = this[Clamp(x0, 0, Width - 1), Clamp(y0 + 1, 0, Height - 1)];
            float h11 = this[Clamp(x0 + 1, 0, Width - 1), Clamp(y0 + 1, 0, Height - 1)];

            float top = h00 + (h10 - h00) * tx;
            float bottom = h01 + (h11 - h01) * tx;
            return top + (bottom - top) * ty;
        }

        /// <summary>Пересэмплирование карты на новый размер сетки.</summary>
        public HeightField Resample(int width, int height)
        {
            var result = new HeightField(width, height);
            for (int y = 0; y < height; y++)
            {
                float v = height > 1 ? (float)y / (height - 1) : 0f;
                for (int x = 0; x < width; x++)
                {
                    float u = width > 1 ? (float)x / (width - 1) : 0f;
                    result[x, y] = SampleNormalized(u, v);
                }
            }
            return result;
        }

        /// <summary>Сглаживание скользящим окном 3x3 с заданным весом (для устранения «ступенек»).</summary>
        public void Smooth(float weight)
        {
            if (weight <= 0f) return;

            var source = Clone();
            for (int y = 0; y < Height; y++)
            {
                for (int x = 0; x < Width; x++)
                {
                    float sum = 0f;
                    int count = 0;
                    for (int dy = -1; dy <= 1; dy++)
                    {
                        int yy = Clamp(y + dy, 0, Height - 1);
                        for (int dx = -1; dx <= 1; dx++)
                        {
                            int xx = Clamp(x + dx, 0, Width - 1);
                            sum += source[xx, yy];
                            count++;
                        }
                    }
                    float avg = sum / count;
                    this[x, y] = this[x, y] * (1f - weight) + avg * weight;
                }
            }
        }

        private static int Clamp(int value, int min, int max) => value < min ? min : value > max ? max : value;
    }
}
