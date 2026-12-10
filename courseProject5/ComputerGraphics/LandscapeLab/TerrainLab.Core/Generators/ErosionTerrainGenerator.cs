namespace TerrainLab.Core.Generators
{
    /// <summary>
    /// Генератор «процессного» типа: карта-основа из шума Перлина, к которой
    /// применена гидравлическая эрозия. В отличие от чисто шумовых методов,
    /// форма рельефа определяется не суммой октав, а моделью стока воды.
    /// </summary>
    public sealed class ErosionTerrainGenerator : ITerrainGenerator
    {
        public string Name => "Эрозионный (fBm + сток)";

        public string Description =>
            "Сначала строится шумовая основа, затем по ней «стекают» десятки тысяч капель: " +
            "они прорезают долины и откладывают наносы. Даёт наиболее естественные формы, " +
            "но требует наибольшего времени.";

        public HeightField Generate(TerrainParameters parameters, Rng rng)
        {
            var p = parameters.Sanitized();

            // Основа — фрактальный шум без постобработки: кривую высот и сглаживание
            // применяем один раз в конце, иначе они исказят работу эрозии.
            var baseParameters = p.Clone();
            baseParameters.HeightCurve = 1f;
            baseParameters.Smoothing = 0f;

            var baseGenerator = new PerlinFbmGenerator();
            var field = baseGenerator.Generate(baseParameters, rng);

            HydraulicErosion.Apply(field, p.ErosionDroplets, p.ErosionStrength, p.ErosionRadius, rng);

            // После эрозии диапазон высот меняется, поэтому постобработка обязательна.
            TerrainPostProcess.Apply(field, p);

            return field;
        }
    }
}
