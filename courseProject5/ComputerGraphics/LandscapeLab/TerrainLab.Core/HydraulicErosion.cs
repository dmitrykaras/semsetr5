using System;
using System.Collections.Generic;

namespace TerrainLab.Core
{
    /// <summary>
    /// Гидравлическая эрозия методом капель (droplet erosion).
    /// Каждая «капля» движется вниз по склону, размывая грунт
    /// и откладывая наносы там, где уклон падает. Модель не
    /// физически строгой, но воспроизводит характерные формы:
    /// долины, конусы выноса, гребни.
    /// </summary>
    public static class HydraulicErosion
    {
        // Доля сохранения направления движения капли.
        private const float Inertia = 0.05f;

        // Ёмкость потока: сколько материала капля может нести.
        private const float CapacityFactor = 4f;

        // Минимальный уклон, ниже которого ёмкость не падает.
        private const float MinSlope = 0.01f;

        // Скорость отложения наносов.
        private const float DepositSpeed = 0.3f;

        // Доля испарения воды за шаг.
        private const float Evaporate = 0.02f;

        // Ускорение капли на склоне.
        private const float Gravity = 4f;

        // Максимальное число шагов жизни капли.
        private const int MaxLifetime = 30;

        /// <summary>
        /// Применяет эрозию к карте высот «на месте».
        /// </summary>
        /// <param name="field">Карта высот (0…1).</param>
        /// <param name="droplets">Количество капель.</param>
        /// <param name="strength">Сила эрозии (0…1).</param>
        /// <param name="radius">Радиус кисти, ячеек.</param>
        /// <param name="rng">ГПСЧ для воспроизводимости.</param>
        public static void Apply(HeightField field, int droplets,
                                 float strength, int radius,
                                 Rng rng)
        {
            if (droplets <= 0 || strength <= 0f) return;

            int w = field.Width;
            int h = field.Height;
            float[] map = field.Raw;

            BuildBrush(radius, out int[] brushDx,
                       out int[] brushDy, out float[] brushWeight);
            int brushSize = brushDx.Length;

            float erodeSpeed = 0.55f * Math.Clamp(strength, 0f, 1f);

            for (int d = 0; d < droplets; d++)
            {
                // Капля появляется в случайной точке карты.
                float posX = rng.NextFloat() * (w - 1);
                float posY = rng.NextFloat() * (h - 1);

                float dirX = 0f;
                float dirY = 0f;
                float speed = 1f;
                float water = 1f;
                float sediment = 0f;

                for (int life = 0; life < MaxLifetime; life++)
                {
                    int nodeX = (int)posX;
                    int nodeY = (int)posY;
                    float offX = posX - nodeX;
                    float offY = posY - nodeY;

                    float height = SampleHeightAndGradient(
                        map, w, h, posX, posY,
                        out float gradX, out float gradY);

                    // Направление: инерция плюс уклон вниз.
                    dirX = dirX * Inertia - gradX * (1f - Inertia);
                    dirY = dirY * Inertia - gradY * (1f - Inertia);

                    float len = MathF.Sqrt(
                        dirX * dirX + dirY * dirY);
                    if (len < 1e-6f) break;  // в локальной впадине

                    dirX /= len;
                    dirY /= len;

                    posX += dirX;
                    posY += dirY;

                    // За границей карты движение прекращается.
                    if (posX < 0f || posX >= w - 1) break;
                    if (posY < 0f || posY >= h - 1) break;

                    float newHeight =
                        SampleHeight(map, w, h, posX, posY);
                    float deltaHeight = newHeight - height;

                    // Переносимый объём зависит от уклона, скорости
                    // и количества воды.
                    float slopeTerm =
                        MathF.Max(-deltaHeight, MinSlope);
                    float capacity = slopeTerm * speed * water
                                     * CapacityFactor;

                    if (sediment > capacity || deltaHeight > 0f)
                    {
                        // Отложение: заполняем подъём или сбрасыв.
                        // избыток материала.
                        float amount = deltaHeight > 0f
                            ? MathF.Min(deltaHeight, sediment)
                            : (sediment - capacity) * DepositSpeed;

                        sediment -= amount;
                        Deposit(map, w, nodeX, nodeY,
                                offX, offY, amount);
                    }
                    else
                    {
                        // Размыв: снимаем материал кистью.
                        float limit =
                            (capacity - sediment) * erodeSpeed;
                        float amount =
                            MathF.Min(limit, -deltaHeight);

                        sediment += Erode(map, w, h, nodeX, nodeY,
                                          amount, brushDx, brushDy,
                                          brushWeight, brushSize);
                    }

                    float speedSq = speed * speed
                                    + deltaHeight * Gravity;
                    speed = MathF.Sqrt(MathF.Max(0f, speedSq));

                    water *= (1f - Evaporate);
                    if (water < 0.01f) break;
                }
            }
        }

        /// <summary>
        /// Билинейное отложение наносов по четырём узлам.
        /// </summary>
        private static void Deposit(float[] map, int w, int x,
                                    int y, float fx, float fy,
                                    float amount)
        {
            Add(map, w, x, y, amount * (1f - fx) * (1f - fy));
            Add(map, w, x + 1, y, amount * fx * (1f - fy));
            Add(map, w, x, y + 1, amount * (1f - fx) * fy);
            Add(map, w, x + 1, y + 1, amount * fx * fy);
        }

        private static void Add(float[] map, int w, int x, int y,
                                float value)
        {
            map[y * w + x] += value;
        }

        /// <summary>
        /// Размыв кистью. Возвращает снятую массу материала.
        /// </summary>
        private static float Erode(float[] map, int w, int h,
                                   int nodeX, int nodeY,
                                   float amount, int[] dx, int[] dy,
                                   float[] weight, int count)
        {
            float total = 0f;

            for (int b = 0; b < count; b++)
            {
                int bx = nodeX + dx[b];
                int by = nodeY + dy[b];
                if (bx < 0 || by < 0) continue;
                if (bx >= w || by >= h) continue;

                int index = by * w + bx;
                float delta = amount * weight[b];

                // Нельзя снять больше, чем есть в ячейке.
                float removed = MathF.Min(
                    delta, MathF.Max(0f, map[index]));
                map[index] -= removed;
                total += removed;
            }

            return total;
        }

        /// <summary>
        /// Выборка высоты и градиента билинейной интерполяцией
        /// по четырём узлам.
        /// </summary>
        private static float SampleHeightAndGradient(
            float[] map, int w, int h, float posX, float posY,
            out float gradX, out float gradY)
        {
            int x = (int)posX;
            int y = (int)posY;
            float fx = posX - x;
            float fy = posY - y;

            int x1 = Math.Min(x + 1, w - 1);
            int y1 = Math.Min(y + 1, h - 1);

            float hNW = map[y * w + x];
            float hNE = map[y * w + x1];
            float hSW = map[y1 * w + x];
            float hSE = map[y1 * w + x1];

            gradX = (hNE - hNW) * (1f - fy) + (hSE - hSW) * fy;
            gradY = (hSW - hNW) * (1f - fx) + (hSE - hNE) * fx;

            return hNW * (1f - fx) * (1f - fy)
                 + hNE * fx * (1f - fy)
                 + hSW * (1f - fx) * fy
                 + hSE * fx * fy;
        }

        private static float SampleHeight(float[] map, int w, int h,
                                          float posX, float posY)
        {
            return SampleHeightAndGradient(map, w, h, posX, posY,
                                           out _, out _);
        }

        /// <summary>
        /// Кисть размытия: круг с линейно убывающим весом,
        /// сумма весов равна единице.
        /// </summary>
        private static void BuildBrush(int radius, out int[] dx,
                                       out int[] dy,
                                       out float[] weight)
        {
            var listDx = new List<int>();
            var listDy = new List<int>();
            var listW = new List<float>();
            float sum = 0f;

            for (int oy = -radius; oy <= radius; oy++)
            {
                for (int ox = -radius; ox <= radius; ox++)
                {
                    float dist = MathF.Sqrt(ox * ox + oy * oy);
                    float brushWeight = radius - dist + 1f;
                    if (brushWeight <= 0f) continue;

                    listDx.Add(ox);
                    listDy.Add(oy);
                    listW.Add(brushWeight);
                    sum += brushWeight;
                }
            }

            dx = listDx.ToArray();
            dy = listDy.ToArray();
            weight = new float[dx.Length];
            for (int i = 0; i < weight.Length; i++)
                weight[i] = listW[i] / sum;
        }
    }
}
