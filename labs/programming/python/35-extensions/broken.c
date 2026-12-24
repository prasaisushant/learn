long add_up(const long *values, int count)
{
    long total = 0;
    for (int i = 0; i <= count; i++)
        total += values[i];
    return total;
}
