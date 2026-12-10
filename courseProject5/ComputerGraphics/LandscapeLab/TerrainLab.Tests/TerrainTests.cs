using System;
using System.Linq;
using TerrainLab.Core;
using TerrainLab.Core.Generators;
using Xunit;

namespace TerrainLab.Tests
{
    /// <summary>
    /// Модульные тесты ядра: воспроизводимость по seed, диапазоны значений,
    /// корректность постобработки, эрозии, растеризации и построения сетки.
    /// </summary>
    public class TerrainTests
    {
        private static TerrainParameters Parameters(int size = 128, int seed = 2026) =>
            new()
            {
                Width = size,
                Height = size,
                Seed = seed,
                Octaves = 5,
                BaseFrequency = 4f,
                SeaLevel = 0.22f,
                HeightCurve = 1.6f,
                ErosionDroplets = 4000,
                ErosionStrength = 0.6f,
                ErosionRadius = 2
            };

        public static TheoryData<ITerrainGenerator> AllGenerators => new()
        {
            new PerlinFbmGenerator(),
            new DiamondSquareGenerator(),
            new ErosionTerrainGenerator()
        };

        [Theory]
        [MemberData(nameof(AllGenerators))]
        public void SameSeed_ProducesIdenticalMaps(ITerrainGenerator generator)
        {
            var p = Parameters(seed: 777);

            var a = generator.Generate(p, new Rng(p.Seed));
            var b = generator.Generate(p, new Rng(p.Seed));

            Assert.Equal(a.Width, b.Width);
            Assert.Equal(a.Height, b.Height);

            for (int i = 0; i < a.Raw.Length; i++)
                Assert.Equal(a.Raw[i], b.Raw[i], 6);
        }

        [Theory]
        [MemberData(nameof(AllGenerators))]
        public void DifferentSeeds_ProduceDifferentMaps(ITerrainGenerator generator)
        {
            var a = generator.Generate(Parameters(seed: 1), new Rng(1));
            var b = generator.Generate(Parameters(seed: 2), new Rng(2));

            double diff = 0;
            for (int i = 0; i < a.Raw.Length; i++)
                diff += Math.Abs(a.Raw[i] - b.Raw[i]);

            Assert.True(diff / a.Raw.Length > 0.01, "Карты при разных seed практически совпали.");
        }

        [Theory]
        [MemberData(nameof(AllGenerators))]
        public void Heights_AreNormalizedToUnitRange(ITerrainGenerator generator)
        {
            var field = generator.Generate(Parameters(), new Rng(42));

            foreach (float v in field.Raw)
            {
                Assert.InRange(v, 0f, 1f);
            }

            var (min, max) = field.Range();
            Assert.Equal(0f, min, 5);
            Assert.Equal(1f, max, 5);
        }

        [Fact]
        public void DiamondSquare_SupportsNonPowerOfTwoSize()
        {
            var generator = new DiamondSquareGenerator();
            var p = Parameters(size: 300);

            var field = generator.Generate(p, new Rng(p.Seed));

            Assert.Equal(300, field.Width);
            Assert.Equal(300, field.Height);
            Assert.All(field.Raw, v => Assert.InRange(v, 0f, 1f));
        }

        [Fact]
        public void Normalize_MapsValuesToUnitRange()
        {
            var field = new HeightField(3, 3)
            {
                [0, 0] = -5f,
                [1, 1] = 0f,
                [2, 2] = 15f
            };

            field.Normalize();

            Assert.Equal(0f, field[0, 0], 6);
            Assert.Equal(1f, field[2, 2], 6);
            Assert.Equal(0.25f, field[1, 1], 6);
        }

        [Fact]
        public void SeaLevelForWaterShare_GivesRequestedShare()
        {
            var field = new PerlinFbmGenerator().Generate(Parameters(256), new Rng(2026));

            float level = TerrainStatistics.SeaLevelForWaterShare(field, 0.3f);
            float actual = TerrainStatistics.ShareAbove(field, level);

            // Квантиль даёт примерно 70 % суши при запросе 30 % воды.
            Assert.InRange(actual, 0.68f, 0.72f);
        }

        [Fact]
        public void Erosion_ChangesReliefButKeepsRange()
        {
            var p = Parameters(256);
            p.ErosionDroplets = 0;
            var noiseGenerator = new PerlinFbmGenerator();
            var before = noiseGenerator.Generate(p, new Rng(99));

            p.ErosionDroplets = 30_000;
            var after = new ErosionTerrainGenerator().Generate(p, new Rng(99));

            double diff = 0;
            for (int i = 0; i < before.Raw.Length; i++)
                diff += Math.Abs(before.Raw[i] - after.Raw[i]);
            diff /= before.Raw.Length;

            Assert.True(diff > 1e-4, "Эрозия не изменила рельеф.");
            Assert.All(after.Raw, v => Assert.InRange(v, 0f, 1f));
        }

        [Fact]
        public void ErosionGeneratorWithoutDroplets_MatchesNoiseGenerator()
        {
            var p = Parameters(128);
            p.ErosionDroplets = 0;

            var noise = new PerlinFbmGenerator().Generate(p, new Rng(5));
            var erosion = new ErosionTerrainGenerator().Generate(p, new Rng(5));

            for (int i = 0; i < noise.Raw.Length; i++)
                Assert.Equal(noise.Raw[i], erosion.Raw[i], 5);
        }

        [Fact]
        public void Renderer_ProducesOpaqueBgraBuffer()
        {
            var field = new PerlinFbmGenerator().Generate(Parameters(64), new Rng(7));
            var p = Parameters(64);

            byte[] pixels = TerrainRenderer.Render(field, p, new TerrainRenderOptions());

            Assert.Equal(64 * 64 * 4, pixels.Length);
            for (int i = 3; i < pixels.Length; i += 4)
                Assert.Equal(255, pixels[i]);
        }

        [Fact]
        public void Mesh_HasExpectedVertexAndTriangleCounts()
        {
            var field = new PerlinFbmGenerator().Generate(Parameters(33), new Rng(7));
            var mesh = TerrainMesh.Build(field, 1, 1.5f, Parameters(33));

            // 33x33 вершины дают 32x32 квада, то есть 2048 треугольников.
            Assert.Equal(33 * 33, mesh.VertexCount);
            Assert.Equal(32 * 32 * 2, mesh.TriangleCount);
            Assert.Equal(mesh.VertexCount * 3, mesh.Positions.Length);
        }

        [Fact]
        public void Rng_SameSeed_ProducesSameSequence()
        {
            var a = new Rng(123);
            var b = new Rng(123);

            for (int i = 0; i < 100; i++)
                Assert.Equal(a.NextUInt(), b.NextUInt());
        }

        [Fact]
        public void Rng_Floats_StayInUnitInterval()
        {
            var rng = new Rng(7);
            var values = Enumerable.Range(0, 10_000).Select(_ => rng.NextFloat()).ToArray();

            Assert.All(values, v => Assert.InRange(v, 0f, 1f));

            double mean = values.Average();
            Assert.InRange(mean, 0.48, 0.52);   // равномерность в грубом приближении
        }

        [Fact]
        public void Rng_Shuffle_PreservesPermutation()
        {
            var rng = new Rng(11);
            int[] values = Enumerable.Range(0, 256).ToArray();

            rng.Shuffle(values);

            Assert.Equal(Enumerable.Range(0, 256), values.OrderBy(v => v));
        }

        [Fact]
        public void HeightField_Resample_KeepsRangeAndSize()
        {
            var field = new PerlinFbmGenerator().Generate(Parameters(64), new Rng(3));
            var resized = field.Resample(100, 80);

            Assert.Equal(100, resized.Width);
            Assert.Equal(80, resized.Height);
            Assert.All(resized.Raw, v => Assert.InRange(v, 0f, 1f));
        }

        [Fact]
        public void Statistics_ProduceSaneValues()
        {
            var p = Parameters(128);
            var field = new PerlinFbmGenerator().Generate(p, new Rng(2026));
            var st = TerrainStatistics.Analyze(field, p);

            Assert.InRange(st.WaterShare, 0f, 1f);
            Assert.InRange(st.MeanSlopeDegrees, 0f, 90f);
            Assert.InRange(st.MaxSlopeDegrees, 0f, 90f);
            Assert.True(st.MeanHeight > 0f && st.MeanHeight < 1f);
            Assert.True(st.PeakCount >= 0);
        }
    }
}
