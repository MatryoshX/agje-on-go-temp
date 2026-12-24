using System.Reflection;
using System.Windows;
using Agje.Core;

namespace Agje.App;

public partial class MainWindow : Window
{
    public MainWindow()
    {
        InitializeComponent();
        var version = Assembly.GetExecutingAssembly().GetName().Version?.ToString(3);
        Summary.Text =
            $"Version {version}\n" +
            $"Hiragana {CharacterSets.Hiragana.Length}, katakana {CharacterSets.Katakana.Length}, " +
            $"joyo {CharacterSets.Joyo.Length}, jinmeiyo {CharacterSets.Jinmei.Length}, " +
            $"kokuji {CharacterSets.Kokuji.Length}\n" +
            $"Themes: {Themes.All.Count}";
        ThemeList.ItemsSource = Themes.All;
    }
}
