using System;

namespace TerrainLab.Core.Generators
{
    /// <summary>
    /// Генератор на основе фрактального синтеза шума Перлина (fBm).
    /// Каждая октава добавляет более мелкие детали с меньшей амплитудой.
    /// </summary>
    public sealed class PerlinFbmGenerator : ITerrainGenerator
    {
        public string Name => "Шум Перлина (fBm)";

        public string Description =>
            "Сумма октав градиентного шума Перлина: крупные формы задаёт первая октава, " +
            "мелкие детали — последующие. Даёт плавный, «дымчатый» рельеф.";

        public HeightField Generate(TerrainParameters parameters, Rng rng)
        {
            var p = parameters.Sanitized();
            var noise = new PerlinNoise(rng);
            var field = new HeightField(p.Width, p.Height);

            float invW = 1f / (p.Width - 1);
            float invH = 1f / (p.Height - 1);

            for (int y = 0; y < p.Height; y++)
            {
                float ny = y * invH * p.BaseFrequency;
                for (int x = 0; x < p.Width; x++)
                {
                    float nx = x * invW * p.BaseFrequency;
                    field[x, y] = noise.Fbm(nx, ny, p.Octaves, p.Lacunarity, p.Gain, p.Style);
                }
            }

            // Нормировка, гипсометрическая кривая и сглаживание — общий шаг для всех генераторов.
            TerrainPostProcess.Apply(field, p);

            return field;
        }
    }
}
