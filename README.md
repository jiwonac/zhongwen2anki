# zhongwen2anki

The [Zhongwen](https://addons.mozilla.org/en-US/firefox/addon/zhongwen/) Chinese learning browser extension allows you to download its vocabulary list as a TSV file. This TSV file has a few issues for importing to Anki out-of-the-box. This script processes the TSV files into a cleaned format so you don't have to. 

## Features

1. Choose simplified or traditional Chinese: no need for both if you're only learning one of the two. 
2. Silhouette: Show how many characters there are in a word. (e.g. `_ _` for 你好)
3. Custom definition separator: Zhongwen uses the diamond symbol (◆) to separate definitions of a word. You can change it to any character (e.g. comma, semicolon). 
4. Additional language definition: Add the definition of a word in another language(s) in addition to English. 
5. Remove subwords: For compound words, Zhongwen adds both the full-length word and single characters. Remove the latter. 
6. Find `Zhongwen-words*.txt` files automatically in a folder. 

## Notes

- Additional language definition is done using `deep-translator`, i.e. Google Translate. 
- Only tested for my personal needs. Go ahead and fork this, but I will not test or add new features. 