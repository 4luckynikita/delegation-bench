function Board({workspace, job}) {
  const query = useQuery({
    queryKey: boardKey(workspace, job),
    queryFn: () => api.status(workspace, job),
    refetchInterval: 100,
  });
  return <output>{renderUnits(query.data)}</output>;
}
