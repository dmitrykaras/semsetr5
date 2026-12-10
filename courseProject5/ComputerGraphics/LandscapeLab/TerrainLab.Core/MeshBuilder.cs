using System;

namespace TerrainLab.Core
{
    /// <summary>
    /// Трёхмерная сетка (mesh), построенная по карте высот.
    /// Хранит массивы вершин, нормалей, текстурных координат и индексов;
    /// преобразование в объекты WPF выполняет слой представления.
    /// </summary>
    public sealed class TerrainMesh
    {
        public float[] Positions { get; private set; } = Array.Empty<float>();
        public float[] Normals { get; private set; } = Array.Empty<float>();
        public float[] TexCoords { get; private set; } = Array.Empty<float>();
        public int[] Indices { get; private set; } = Array.Empty<int>();

        /// <summary>Изображение для текстуры поверхности (BGRA32).</summary>
        public byte[] Texture { get; set; } = Array.Empty<byte>();
        public int TextureWidth { get; set; }
        public int TextureHeight { get; set; }

        public int VertexCount => Positions.Length / 3;
        public int TriangleCount => Indices.Length / 3;

        /// <summary>
        /// Построение сетки по карте высот. Шаг <paramref name="step"/> задаёт
        /// прореживание: при step = 4 из карты 2048x2048 получается сетка 513x513 вершин.
        /// </summary>
        /// <param name="field">Карта высот.</param>
        /// <param name="step">Шаг выборки вершин.</param>
        /// <param name="verticalExaggeration">Усиление рельефа по вертикали.</param>
        /// <param name="p">Параметры местности (размер участка и перепад высот).</param>
        public static TerrainMesh Build(HeightField field, int step, float verticalExaggeration, TerrainParameters p)
        {
            step = Math.Max(1, step);

            int nx = (field.Width - 1) / step + 1;
            int nz = (field.Height - 1) / step + 1;

            var positions = new float[nx * nz * 3];
            var normals = new float[nx * nz * 3];
            var texCoords = new float[nx * nz * 2];
            var indices = new int[(nx - 1) * (nz - 1) * 6];

            // Горизонтальный масштаб приводим к единичному квадрату, чтобы сцена
            // не зависела от размера участка в метрах.
            float sx = 1f / (nx - 1);
            float sz = 1f / (nz - 1);
            float sy = (p.HeightMeters / p.AreaSizeMeters) * verticalExaggeration;

            for (int j = 0; j < nz; j++)
            {
                int srcY = Math.Min(j * step, field.Height - 1);
                for (int i = 0; i < nx; i++)
                {
                    int srcX = Math.Min(i * step, field.Width - 1);
                    int v = j * nx + i;

                    float h = field[srcX, srcY];

                    positions[v * 3 + 0] = i * sx - 0.5f;
                    positions[v * 3 + 1] = h * sy;
                    positions[v * 3 + 2] = j * sz - 0.5f;

                    texCoords[v * 2 + 0] = (float)i / Math.Max(1, nx - 1);
                    texCoords[v * 2 + 1] = (float)j / Math.Max(1, nz - 1);

                    // Нормаль по центральным разностям исходной карты.
                    int xm = Math.Max(srcX - step, 0);
                    int xp = Math.Min(srcX + step, field.Width - 1);
                    int ym = Math.Max(srcY - step, 0);
                    int yp = Math.Min(srcY + step, field.Height - 1);

                    float dzdx = (field[xp, srcY] - field[xm, srcY]) * sy;
                    float dzdz = (field[srcX, yp] - field[srcX, ym]) * sy;

                    float nxx = -dzdx;
                    float nyy = 1f;
                    float nzz = -dzdz;
                    float len = MathF.Sqrt(nxx * nxx + nyy * nyy + nzz * nzz);

                    normals[v * 3 + 0] = nxx / len;
                    normals[v * 3 + 1] = nyy / len;
                    normals[v * 3 + 2] = nzz / len;
                }
            }

            int t = 0;
            for (int j = 0; j < nz - 1; j++)
            {
                for (int i = 0; i < nx - 1; i++)
                {
                    int v0 = j * nx + i;
                    int v1 = v0 + 1;
                    int v2 = v0 + nx;
                    int v3 = v2 + 1;

                    // Первый треугольник квада.
                    indices[t++] = v0;
                    indices[t++] = v2;
                    indices[t++] = v1;

                    // Второй треугольник квада.
                    indices[t++] = v1;
                    indices[t++] = v2;
                    indices[t++] = v3;
                }
            }

            return new TerrainMesh
            {
                Positions = positions,
                Normals = normals,
                TexCoords = texCoords,
                Indices = indices
            };
        }
    }
}
