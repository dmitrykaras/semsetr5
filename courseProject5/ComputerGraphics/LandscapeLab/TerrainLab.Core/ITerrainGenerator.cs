namespace TerrainLab.Core
{
    /// <summary>
    /// Общий интерфейс генератора рельефа. Все генераторы получают один и тот же
    /// экземпляр ГПСЧ, поэтому результат определяется только параметрами и seed.
    /// </summary>
    public interface ITerrainGenerator
    {
        /// <summary>Краткое название для интерфейса и отчётов.</summary>
        string Name { get; }

        /// <summary>Пояснение принципа работы (выводится в интерфейсе).</summary>
        string Description { get; }

        /// <summary>Построение карты высот по набору параметров.</summary>
        HeightField Generate(TerrainParameters parameters, Rng rng);
    }
}
